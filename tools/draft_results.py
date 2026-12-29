"""Drafts the company-file update for US companies whose newer quarter is already filed with the SEC (a 10-Q or
10-K), so a stale file need not wait for the weekly reading. Nothing in data/ changes unless you ask with --apply.

    python tools/draft_results.py                  # every US-listed company in data/companies with a newer filing
    python tools/draft_results.py --tickers NVDA   # only these
    python tools/draft_results.py --apply NVDA     # write the checked draft into data/companies/nvda.yaml

A draft (output/drafts/<TICKER>.yaml) holds the filed quarter's figures in the file's own fields – the period, the
quarter's net income (or diluted EPS, for a file that uses eps_per_period), diluted shares, cash and debt – and a
`check:` list of what it cannot fill: hand-made adjustments, adjusted earnings, metals, the period label's style –
and any figure the file counts another way than the SEC tags do (worked out from the file's own last quarter).
--apply refuses a file with such parts; read those in by hand (the /weekly routine).

Figures come from the SEC's company facts (data.sec.gov, one request per company, the contact from sec.user_agent);
quarters are worked out as in the US screen (valuescreen/us_fundamentals.py). Money in $m, shares in millions.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from valuescreen import loader, sec  # noqa: E402
from valuescreen import us_fundamentals as uf  # noqa: E402

FACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{:010d}.json"
DRAFTS = ROOT / "output" / "drafts"
TICKERS_CACHE = ROOT / "output" / "us" / "company_tickers.json"
# The balance tags the drafter reads (wider than the US screen's: a single bond's DebtInstrumentCarryingAmount is no total)
CASH_TAGS = uf.INSTANT_TAGS["cash"]
ST_TAGS = [*uf.INSTANT_TAGS["st_investments"], "DebtSecuritiesCurrent"]   # the balance sheet's line, not a footnote's
DEBT_TOTAL_TAGS = ["LongTermDebt", "LongTermNotesAndLoans", "LongTermDebtAndCapitalLeaseObligations", "DebtAndCapitalLeaseObligations",
                   "DebtLongtermAndShorttermCombinedAmount"]
LT_INVEST_TAGS = ["AvailableForSaleSecuritiesDebtSecuritiesNoncurrent", "MarketableSecuritiesNoncurrent", "LongTermInvestments"]
CURRENT_DEBT_TAGS = [*uf.INSTANT_TAGS["debt_current"], "NotesPayableCurrent"]
SAME = 0.02   # the file's last quarter and the SEC's figures for it agree within this: the file counts the same way
SHIFT = 0.3    # a balance or share figure this far from the file's is checked by hand (a tag mix-up, an acquisition)
HAND_MADE = ("adjustments", "adj_net_income", "owner_earnings", "da", "sustaining_capex")   # earnings fields SEC can't give
PAUSE = 0.15   # the SEC asks for at most 10 requests a second


def _filed(facts, tags, end: dt.date, unit="USD"):
    """(filed date, form, accession) of the fact that gave the quarter ending `end`."""
    best = None
    for t in tags:
        for f in facts.get("facts", {}).get("us-gaap", {}).get(t, {}).get("units", {}).get(unit, []):
            if f["end"] == end.isoformat() and (best is None or f["filed"] > best["filed"]):
                best = f
    return (best["filed"], best.get("form"), best.get("accn"), best.get("fy"), best.get("fp")) if best else (None,) * 5


def _instant(facts, tags, end: dt.date):
    for t in tags:
        for k, f in uf._entries(facts, t).items():
            if not isinstance(k, tuple) and uf._d(k) == end:
                return f["val"]
    return None


def _three_months(facts, tags, end: dt.date, unit):
    """A figure filed for exactly the quarter ending `end` (80–100 days), or None – per-share figures and share counts
    cannot be worked out by subtraction the way money can."""
    for t in tags:
        for k, f in uf._entries(facts, t, unit).items():
            if isinstance(k, tuple) and k[0] and uf._d(k[1]) == end and 80 <= (uf._d(k[1]) - uf._d(k[0])).days <= 100:
                return f["val"]
    return None


def quarter(facts: dict, near: dt.date | None = None) -> dict | None:
    """The latest filed quarter, or the one ending within 10 days of `near`: {end, net_income, eps, eps_derived,
    shares, cash, debt, filed, form, accn, fy, fp} (money in $m, shares in millions)."""
    ni = uf._best(facts, uf.FLOW_TAGS["net_income"], uf._quarters)
    if near is not None:
        ni = {e: v for e, v in ni.items() if abs((e - near).days) <= 10}
    if not ni:
        return None
    end = max(ni)
    eps = _three_months(facts, uf.EPS_TAGS, end, "USD/shares")
    eps_derived = eps is None
    if eps is None:   # a 10-K's fourth quarter: the year − nine months (close, not exact)
        eps = uf._best(facts, uf.EPS_TAGS, uf._quarters, unit="USD/shares").get(end)
    shares = _three_months(facts, uf.SHARE_TAGS["us-gaap"][:1], end, "shares")
    if shares is None:   # the fourth quarter: the year's diluted average
        shares = uf._best(facts, uf.SHARE_TAGS["us-gaap"][:1], uf._years, unit="shares").get(end)
    cash = _instant(facts, CASH_TAGS, end)
    st = _instant(facts, ST_TAGS, end) or 0.0
    totals = [v for v in (_instant(facts, [t], end) for t in DEBT_TOTAL_TAGS) if v]
    parts = [_instant(facts, uf.INSTANT_TAGS[k], end) for k in ("debt_noncurrent", "debt_current")]
    if any(parts):
        totals.append(sum(p for p in parts if p))
    debt = max(totals) if totals else None
    options = ways(facts, end)
    filed, form, accn, fy, fp = _filed(facts, uf.FLOW_TAGS["net_income"], end)
    return dict(end=end, net_income=ni[end] / 1e6, eps=eps, eps_derived=eps_derived, shares=shares / 1e6 if shares else None,
                cash=(cash + st) / 1e6 if cash is not None else None, debt=debt / 1e6 if debt is not None else None,
                filed=filed, form=form, accn=accn, fy=fy, fp=fp, options=options)


def ways(facts, end: dt.date) -> dict:
    """The ways a file may count cash and debt, each worked out for `end` in $m: {"cash": {how: value}, "debt": {…}}.
    A draft takes the way that gives the file's own last quarter."""
    def get(tags):
        v = _instant(facts, tags, end)
        return v / 1e6 if v is not None else None
    cash, st, lt = get(CASH_TAGS), get(ST_TAGS), get(LT_INVEST_TAGS)
    out = {"cash": {}, "debt": {}}
    if cash is not None:
        out["cash"]["cash and equivalents"] = cash
        if st:
            out["cash"]["cash and short-term investments"] = cash + st
            if lt:
                out["cash"]["cash, short- and long-term investments"] = cash + st + lt
    for t in DEBT_TOTAL_TAGS:
        if (v := get([t])) is not None:
            out["debt"][t] = v
    long_part = get(uf.INSTANT_TAGS["debt_noncurrent"]) or get(["LongTermNotesAndLoans"])
    if long_part is not None:
        out["debt"]["long-term part"] = long_part
        if (now := get(CURRENT_DEBT_TAGS)) is not None:
            out["debt"]["long-term + current part"] = long_part + now
    return out


def label(q: dict) -> str:
    fp = "Q4" if q["fp"] == "FY" else (q["fp"] or "Q?")
    fy = f"-FY{q['fy'] % 100:02d}" if q.get("fy") else ""
    return f"{fp}{fy} ({q['end']:%b})"


def basis(c: dict, prev: dict | None) -> list[str]:
    """Check lines where the file's own last quarter differs from what the same SEC tags give for it – the file counts
    that figure another way (adjusted earnings, long-term investments in cash, debt with leases …)."""
    if not prev:
        return ["the file's last quarter is not in the SEC facts – cannot check it counts the same way"]
    e, bal = c.get("earnings", {}), c.get("balance", {}) if isinstance(c.get("balance"), dict) else {}
    pairs = [("shares", c.get("shares_m"), prev["shares"]), ("cash", bal.get("cash"), prev["cash"]),
             ("debt", bal.get("debt"), prev["debt"])]
    if "eps_per_period" in e:
        pairs.append(("diluted EPS", e["eps_per_period"], prev["eps"]))
    elif "net_income" in e:
        pairs.append(("net income", e["net_income"], prev["net_income"]))
    out = []
    for name, mine, theirs in pairs:
        if mine and theirs is not None and abs(theirs / mine - 1) > SAME:
            out.append(f"basis: the file's {name} for {prev['end']} is {mine:,.2f}, the SEC tags give {theirs:,.2f} – the file "
                       f"counts it another way; take the new figure from the filing on the file's basis")
    return out


def draft(c: dict, q: dict, prev: dict | None = None) -> dict:
    """The update for company file `c` from quarter `q`: {proposed: {...}, check: [...]}. `prev`: the SEC's figures for
    the file's own quarter, to check the file counts the same way."""
    e = c.get("earnings", {})
    proposed = {"period": {"label": label(q), "end": q["end"].isoformat(), "per_year": 4, "reported": q["filed"]}}
    check = [f"period label: '{label(q)}' is a guess – the file's style is '{c['period'].get('label')}'"]
    if "eps_per_period" in e:
        if q["eps"] is None:
            check.append("diluted EPS for the quarter is not in the SEC facts – read it from the release")
        else:
            proposed["earnings"] = {"eps_per_period": round(q["eps"], 4)}
            check.append("note: this is GAAP diluted EPS – right if the file is on GAAP, as its earlier quarters should show")
            if q["eps_derived"]:
                check.append("diluted EPS is the year − nine months (no three-month figure filed) – check it against the release")
    else:
        proposed["earnings"] = {"net_income": round(q["net_income"], 1)}
    hand = [k for k in HAND_MADE if k in e]
    if hand:
        check.append(f"the file has hand-made earnings parts ({', '.join(hand)}) – carry them forward from the release"
                     f" (GAAP net income this quarter: {q['net_income']:,.1f})")
    if q["shares"]:
        proposed["shares_m"] = round(q["shares"], 1)
    bal = c.get("balance", {})
    if isinstance(bal, dict) and ("cash" in bal or "debt" in bal):
        proposed["balance"] = {k: round(v, 1) for k, v in (("cash", q["cash"]), ("debt", q["debt"])) if v is not None}
        if q["debt"] is None:
            check.append("debt is not in the SEC facts in a standard tag – check the balance sheet")
    elif bal:
        check.append("the file's balance is not plain cash / debt – update it by hand")
    if prev:
        bal = c.get("balance") if isinstance(c.get("balance"), dict) else {}
        for name in ("cash", "debt"):
            mine = bal.get(name)
            match = sorted((abs(v / mine - 1), how) for how, v in prev["options"][name].items() if mine and abs(v / mine - 1) <= SAME)
            match = [how for _, how in match]   # the closest first
            if name in proposed.get("balance", {}) and match and match[0] in q["options"][name]:
                proposed["balance"][name] = round(q["options"][name][match[0]], 1)
                prev[name] = prev["options"][name][match[0]]
                check.append(f"note: {name} counted as {match[0]}, as the file's last quarter is")
    check += basis(c, prev)
    for name, new, old in (("shares", proposed.get("shares_m"), c.get("shares_m")),
                           ("cash", proposed.get("balance", {}).get("cash"), bal.get("cash") if isinstance(bal, dict) else None),
                           ("debt", proposed.get("balance", {}).get("debt"), bal.get("debt") if isinstance(bal, dict) else None)):
        if new is not None and old and abs(new / old - 1) > SHIFT:
            check.append(f"{name} {new:,.1f} is {new / old - 1:+.0%} from the file's {old:,.1f} – check the tag or the event")
    for part in ("metals", "dilution", "forward"):
        if c.get(part):
            check.append(f"the file's `{part}:` block is not drafted – update it from the release")
    return {"ticker": c["ticker"], "file_period": c["period"].get("label"), "file_end": str(c["period"]["end"]),
            "sec": {"form": q["form"], "filed": q["filed"], "accession": q["accn"], "quarter_end": q["end"].isoformat()},
            "proposed": proposed, "check": check}


def apply(path: Path, d: dict) -> list[str]:
    """Writes a draft's proposed fields into the company file; refuses when something needs a hand."""
    blocking = [x for x in d["check"] if not x.startswith(("period label", "note:"))]
    if blocking:
        return [f"{d['ticker']}: not applied – " + "; ".join(blocking)]
    c = yaml.safe_load(path.read_text())
    p = d["proposed"]
    c["period"] = {**{k: v for k, v in c["period"].items() if k != "next_report"}, **p["period"]}
    c["earnings"] = {**c.get("earnings", {}), **p.get("earnings", {})}
    for k in ("shares_m",):
        if k in p:
            c[k] = p[k]
    if "balance" in p:
        c["balance"] = {**c["balance"], **p["balance"]}
    src = f"SEC {d['sec']['form']} filed {d['sec']['filed']} ({d['sec']['accession']}) – tools/draft_results.py"
    c["sources"] = [src, *[s for s in c.get("sources", []) if s != src]]
    path.write_text(yaml.safe_dump(c, sort_keys=False, allow_unicode=True, width=140))
    return [f"{d['ticker']}: applied to {path.relative_to(ROOT)} – check the period label"]


def candidates(companies: dict, ciks: dict, only: set | None) -> list[tuple[str, int]]:
    out = []
    for t, c in companies.items():
        if only and t not in only:
            continue
        sym = c.get("yahoo", t)
        if c.get("currency") != "USD" or "." in sym or "=" in sym:
            continue
        cik = ciks.get(sym.upper().replace(".", "-"))
        if cik:
            out.append((t, cik))
    return out


def fetch_facts(cik: int) -> dict:
    with sec._open(FACTS_URL.format(cik)) as resp:
        return json.loads(resp.read())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--tickers", help="comma-separated")
    ap.add_argument("--apply", metavar="TICKER", help="write this company's draft into its file")
    a = ap.parse_args(argv)
    folder = loader.companies_folder(None)
    if a.apply:
        t = a.apply.upper()
        path = DRAFTS / f"{t}.yaml"
        if not path.exists():
            print(f"no draft for {t} – run tools/draft_results.py --tickers {t} first")
            return 1
        said = apply(folder / f"{t.lower()}.yaml", yaml.safe_load(path.read_text()))
        print("\n".join(said))
        if "applied" in said[0] and "not applied" not in said[0]:
            path.unlink()   # done: the brief should not list it again
        return 0
    companies = loader.load_companies(folder)
    only = {x.strip().upper() for x in a.tickers.split(",")} if a.tickers else None
    wanted = candidates(companies, sec.company_tickers(TICKERS_CACHE), only)
    DRAFTS.mkdir(parents=True, exist_ok=True)
    made = 0
    for t, cik in wanted:
        try:
            facts = fetch_facts(cik)
            q = quarter(facts)
            prev = quarter(facts, loader.dt.date.fromisoformat(str(companies[t]["period"]["end"])))
        except Exception as e:  # noqa: BLE001 - one company must not stop the rest
            print(f"· {t}: SEC facts unavailable ({e.__class__.__name__})")
            continue
        finally:
            time.sleep(PAUSE)
        path = DRAFTS / f"{t}.yaml"
        if not q or q["end"] <= loader.dt.date.fromisoformat(str(companies[t]["period"]["end"])):
            path.unlink(missing_ok=True)   # the file is up to date: an old draft would only mislead
            continue
        d = draft(companies[t], q, prev)
        path.write_text(yaml.safe_dump(d, sort_keys=False, allow_unicode=True, width=140))
        made += 1
        print(f"draft  {t:6} {d['file_period']} → {d['proposed']['period']['label']}, {q['form']} filed {q['filed']}"
              + (f"  (check: {len(d['check'])})" if d["check"] else ""))
    print(f"{made} draft(s) in {DRAFTS.relative_to(ROOT)} from {len(wanted)} US companies")
    return 0


if __name__ == "__main__":
    sys.exit(main())

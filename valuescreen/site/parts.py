"""Pieces the page writers share (lists.py, screens.py): what a list run hands them besides its results
(ReportExtras), the settings panel's rules and the funnel, the backtest's data and notes, the Quality cell, and a
company's Screener.in link. Text comes back as the app's rich text (**bold**, line breaks), never HTML.
"""
from __future__ import annotations

import re
import statistics
from dataclasses import dataclass, field

from .. import growth_screen as G
from .. import style as S
from ..fmt import day
from ..wording import npa_summary

GRADE_ORDER = {"A": 0, "B": 1, "C": 2, "D": 3, "n/m": 4}


def short_action(action: str) -> str:
    """The pill's word: 'Buy – start (≤ 15x)' → 'Buy', 'Watch / hold' → 'Watch'; the full text goes in the hover card."""
    word = action.split(" – ")[0]
    return {"Watch / hold": "Watch", "No valid value": "No value"}.get(word, word)


SCREENER_RE = re.compile(r"https?://(?:www\.)?screener\.in/company/[^\s,;)]+", re.I)


def screener_url(c: dict) -> str | None:
    """The company's Screener.in page: the one named in its sources, else built from the NSE / BSE ticker; None for
    companies not listed in India."""
    for s in c.get("sources", []):
        m = SCREENER_RE.search(str(s))
        if m:
            return m.group(0).rstrip(".")
    if str(c.get("yahoo", "")).upper().endswith((".NS", ".BO")):
        return f"https://www.screener.in/company/{c['ticker']}/consolidated/"
    return None


INDIA_SCREEN_TAIL = "Flags: promoter holding falling; pledged shares are not in the data yet."


def quality_text(r) -> str:
    """A growth company's Quality cell: P/B (or P/ABV) against its fair multiple and the NPA for banks and NBFCs, cash
    conversion for the rest, else the free-cash-flow yield."""
    if r.get("pb") is not None and r.get("fair_pb") is not None:
        label = "P/ABV" if (r.get("asset_quality") or {}).get("bad_loans_ps") else "P/B"
        npa = npa_summary(r).replace(" gross · ", " / ").replace(" net", "")
        return f"{label} {r['pb']:.1f}\nfair {r['fair_pb']:.1f}{' · ' + npa if npa else ''}"
    if r.get("cash_conversion") is not None:
        return f"cash {r['cash_conversion'] * 100:.0f}%"
    if r.get("fcf_ps") is not None and r.get("price"):
        return f"FCF {r['fcf_ps'] / r['price'] * 100:.1f}%"
    return "–"


def screen_quality(r: dict) -> str:
    """The growth screen's Quality cell: for banks and NBFCs the 5-year ROE over P/B (or P/ABV) against the fair
    multiple and their NPA; for the rest cash conversion. The ROE is the one behind the fair multiple (fair P/B =
    5-year ROE × the no-growth multiple)."""
    src = r.get("quality_src") or {}
    if not src:
        return "–"
    roe = (src["fair_pb"] / src["no_growth_multiple"]
           if src.get("pb") is not None and src.get("fair_pb") is not None and src.get("no_growth_multiple") else None)
    return (f"ROE {roe*100:.0f}%\n" if roe is not None else "") + quality_text(src)


SLIDERS = [   # (setting, label, step, min, max) – the panel's sliders; percentages in %
    ("pe", "Max P/E", 0.5, 5, 40), ("growth", "Min EPS growth", 1, 0, 40), ("ret", "Min 5-yr return", 0.5, 0, 25),
    ("years", "Holding years", 1, 1, 10), ("exit", "Exit multiple", 1, 5, 30), ("promoters", "Min promoters", 1, 0, 90),
    ("roe", "Min ROE", 1, 0, 30), ("roe_fin", "Min ROE, financials", 1, 0, 25), ("de", "Max debt-to-equity", 0.1, 0, 3)]
QUALITY_SLIDERS = ("roe", "roe_fin", "de")   # shown only where the list sets the quality check (Nifty 50)
PCT_SETTINGS = ("growth", "ret", "promoters", "roe", "roe_fin")


def panel_rules(rows: list[dict], s: dict, market: str = "india", word: str = "five") -> dict:
    """The rules the settings panel starts from, and the sliders' bounds, as web/src/lib/screen.ts reads them. `market` "us"
    marks the US variant; an India list with no promoter holding in its files gets no promoter controls."""
    q = G.quality(s)   # the quality check: off (0, 0, no debt limit) unless the list sets it
    rules = {"pe": s["max_pe"], "growth": s["min_eps_cagr"], "ret": s["min_return"], "years": s["years"], "exit": s["exit_multiple"],
             "haircut": s["growth_haircut"], "cap": s["max_assumed_growth"], "promoters": s.get("min_promoter", 0.0),
             "pe0": s["max_pe"], "growth0": s["min_eps_cagr"], "near_pe": s["near_max_pe"], "near_growth": s["near_min_eps_cagr"],
             **G.filters(s, rows), "all": False, "rules_word": word,
             "roe": q["roe"], "roe_fin": q["roe_fin"], "de": q["de"], "fin": q["fin"],
             "bounds": {k: [lo / 100, hi / 100] if k in PCT_SETTINGS else [lo, hi] for k, _, _, lo, hi in SLIDERS}}
    rules["market"] = market
    rules["no_promoters"] = bool(market == "india" and rows and not G.promoter_rule(s, rows))
    return rules


def rule_word(s: dict, market: str, rows: list[dict] | None) -> str:
    """How many rules apply, as a word: five; one fewer on an India list whose files carry no promoter holding (the
    promoter rule cannot apply, so it is not listed), one more where the list sets the quality check."""
    no_data = market == "india" and not G.promoter_rule(s, rows)
    n = 5 - bool(no_data) + (market == "india" and G.quality_on(G.quality(s)))
    return {4: "four", 5: "five", 6: "six"}[n]


FUNNEL_WORDS = {"after guards": "have clean books and a profit every year", "+ growth": "grew fast enough",
                "+ P/E": "are cheap enough", "+ 5-yr return": "promise enough return",
                "+ quality": "pass the quality check",
                "+ promoters": "have enough promoter holding", "+ government-owned rule": "are not government-owned"}


def funnel_steps(rows: list[dict], s: dict | None = None) -> list[tuple[str, int]]:
    """How many companies survive each rule at the default settings – the same steps as funnel() in screen.ts. With the
    screen's config `s`, its default switches (growth_screen.filters) narrow the start and add their own steps."""
    f = G.filters(s or {}, rows)
    left = [r for r in rows if G.in_universe(r, f)]
    steps = [("Start", len(left))]
    tests = [("after guards", lambda r: not r["guards"]), ("+ growth", lambda r: "growth" not in r["missed"]),
             ("+ P/E", lambda r: "pe" not in r["missed"]), ("+ 5-yr return", lambda r: "return" not in r["missed"])]
    q = G.quality(s or {})
    if G.quality_on(q):
        tests.append(("+ quality", lambda r: not G.quality_guards(r, q)))
    if f["prule"]:
        tests.append(("+ promoters", lambda r: r["promoters"] is not None and r["promoters"] >= (s or {}).get("min_promoter", 0.0)))
    if f["psu"]:
        tests.append(("+ government-owned rule", lambda r: not r["state_owned"]))
    for label, test in tests:
        left = [r for r in left if test(r)]
        steps.append((label, len(left)))
    return steps


def _and_list(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def backtest_data(results: list[dict], cfg: dict, href) -> dict:
    """What the settings panel (web/src/lib/screen.ts) needs to re-pick the backtest with the panel's settings: on each start date every stock
    that could pass (no guard, a P/E, growth over 5 and 3 years, every year profitable) with its figures then and its
    return since; all screened as averages (with and without the cyclicals) – they do not depend on the rules."""
    first = results[0]
    years = cfg[first.get("rules", "growth_screen")]["years"]
    names, links, starts = {}, {}, []
    r5 = lambda x: None if x is None else round(x, 5)  # noqa: E731
    max_pe, min_growth = next(x[4] for x in SLIDERS if x[0] == "pe"), next(x[3] for x in SLIDERS if x[0] == "growth") / 100
    for b in results:
        ret, rows = b["ret"], []
        for r in b["all_rows"]:   # what can pass somewhere within the sliders' ranges
            if (r["guards"] or r["pe"] is None or r["pe"] > max_pe or r["eps_cagr_5y"] is None or r["eps_cagr_3y"] is None
                    or not r["every_year_positive"] or min(r["eps_cagr_5y"], r["eps_cagr_3y"]) < min_growth):
                continue
            names[r["ticker"]], links[r["ticker"]] = r["name"], href(r["ticker"])
            row = {"t": r["ticker"], "price": r["price"], "eps": r["eps"], "pe": r["pe"], "c5": r["eps_cagr_5y"],
                   "c3": r["eps_cagr_3y"], "ret": r5(r[ret]), "lfy": r["last_fy"]}
            if r["nc"]:
                row["nc"] = r["nc"]
            if r["promoters"] is not None:
                row["prom"] = r["promoters"]
            for k, key in (("roe", "roe"), ("de", "de")):   # the quality check then (from that year's statements)
                if r.get(key) is not None:
                    row[k] = r[key]   # unrounded: the browser compares it with the bar exactly as Python does
            if r.get("financial"):
                row["fin"] = True
            if b["dividends"]:
                row["pr"] = r5(r["price_return"])
            row.update({k: True for k, on in (("so", r.get("state_owned")), ("cyc", r.get("cyclical")),
                                              ("short", r["growth_years"] < years)) if on})
            rows.append(row)
        nocyc = [r[ret] for r in b["all_rows"] if not r.get("cyclical") and r[ret] is not None]
        every = [r[ret] for r in b["all_rows"] if r[ret] is not None]   # everyone: b's own averages may leave out cyclicals
        starts.append({"label": day(b["start"]), "years": b["years"], "n": len(b["all_rows"]),
                       "all": sum(every) / len(every) if every else None, "median": statistics.median(every) if every else None,
                       "n_nocyc": sum(1 for r in b["all_rows"] if not r.get("cyclical")),
                       "all_nocyc": sum(nocyc) / len(nocyc) if nocyc else None,
                       "median_nocyc": statistics.median(nocyc) if nocyc else None, "index": b["index_price"],
                       "note": skipped_note(b), "rows": rows})
    return {"us": not first["dividends"], "years": years, "names": names, "links": links, "starts": starts}


def backtest_quality_note(results: list[dict]) -> str:
    """Who had no yearly statements on a start date, so cannot pass the quality check – or ""."""
    missing = [(b, b["no_statements"]) for b in results if b.get("no_statements")]
    if missing and all(m == missing[0][1] for _, m in missing) and len(missing[0][1]) <= 5:   # the same few stocks every date
        names = _and_list(list(missing[0][1]))
        return (f'The quality check uses the yearly statements known on each date; {names} '
                f'{"has" if len(missing[0][1]) == 1 else "have"} none in the data, so cannot pass it.')
    if missing:
        return ('The quality check uses the yearly statements known on each date; '
                + "; ".join(f'{len(m)} of the {b["screened"]} screened had none for {day(b["start"])}' for b, m in missing)
                + ' – they cannot pass it.')
    return ""


def skipped_note(b: dict) -> str:
    """Who was left out on a start date, as plain text."""
    if not b.get("dividends", True):
        left = [f'{len(v)} {k}' for k, v in b["skipped"].items() if v]
        return f'Of today\'s members, left out: {", ".join(left)}.'
    short = (f' {b["short_history"]} stocks had one year too few of EPS then for 5-year growth (the data starts at FY2017): '
             f'growth and the hold were measured over 4 years.' if b["short_history"] else "")
    return f'{len(b["skipped"]["not listed then"])} of today\'s members were not listed then and are left out.{short}'


def state_owned_line(results: list[dict], ret: str) -> str:
    """How the state-owned picks did, from the results: how many of the picks were government-owned and on which start
    dates the best pick was one – an empty string when none was."""
    picks = [r for b in results for r in b["picks"]]
    so = [r for r in picks if r.get("state_owned")]
    if not so:
        return ""
    best = [(b, b["best"]) for b in results if b["best"] and b["best"].get("state_owned")]
    n_dates = sum(1 for b in results if b["picks"])
    winners = len(best) * 2 >= n_dates   # the best pick was state-owned on at least half the start dates
    head = (f'**State-owned companies were {"most of " if len(so) * 2 > len(picks) else ""}the winners:** ' if winners
            else "**State-owned picks:** ")
    tops = "; ".join(f'{r["ticker"]} {S.pct(r[ret], 0)} since {day(b["start"])}' for b, r in best)
    return (f'{head}{len(so)} of the {len(picks)} picks were government-owned'
            + (f', and the best pick was one on {len(best)} of the {n_dates} start dates with picks ({tops})' if best else "")
            + '. Tick Exclude government-owned above to see the rules without them.')


PROMOTER_NOTE = "Promoter rule not applied before 2025: data not available."


@dataclass
class ReportExtras:
    """What a list run hands the page writers besides its results: previous-run figures, technicals, ETF
    look-throughs, the scenario grids, the run log, the price charts, the Markets rows and the screens."""
    previous: dict = field(default_factory=dict)
    tech: dict = field(default_factory=dict)
    lookthroughs: list = field(default_factory=list)
    scenario_grids: list = field(default_factory=list)   # report.scenario_grids
    log_lines: list = field(default_factory=list)
    price_charts: dict = field(default_factory=dict)
    market_rows: list = field(default_factory=list)
    screen_rows: list = field(default_factory=list)   # the growth screen (lists with `screen: growth` or `us-growth`)
    screen_style: dict = field(default_factory=dict)  # the screen's options: key, owners, tail (the US variant), panel
    resource_rows: list = field(default_factory=list)  # the resource screen (lists with `screen: resource`)
    peers: dict | None = None                         # peers.table (list setting `peers: true`); None = no section
    hide_spot: bool = False                           # leave the metal spot prices out of the header (list setting)
    backtest: list = field(default_factory=list)      # backtest.run results (list setting `backtest:`), shown after the screen
    index_name: str = ""
    buy_zone: list | None = None                      # buy_zone.rows (list setting `buy_zone: true`); None = no section
    decisions: list = field(default_factory=list)     # buy_zone.load_decisions – only `public: true` entries are shown

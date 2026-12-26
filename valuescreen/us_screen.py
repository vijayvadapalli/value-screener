"""Quick screen of the S&P 500 and Nasdaq-100 – the same reverse-DCF test as the tech and Nifty reports, on official data.

For each company (SEC filings; Yahoo for the few foreign filers):
- Earnings per share = the last twelve months' net income ÷ shares outstanding, with the playbook's sector rules:
  financials = average of that and book value × 5-year return on equity, no net cash; energy and materials (cyclicals)
  = average of that and the 5-year average; real estate is not valued (its earnings are distorted by depreciation).
- Value with no growth, and the yearly growth the price needs (5 years, 15x exit, discounted at 10%).
- Signal: green ≤ 5% a year, blue 5–25%, red ≥ 25% or no positive earnings; cheap cyclicals, cash conversion below
  70% and lenders with bad-loan warning signs are capped at blue.
- Lenders (financials with a loan book): book value less nonaccrual loans not covered by the allowance; flags for
  nonaccrual loans above 2% of loans, an allowance below them, or net charge-offs up by half (asset_quality.py).
- Quality: free-cash-flow yield, return on equity, 5-year cash conversion, share count change over 3 years (buybacks
  below zero, dilution above), debt ÷ EBITDA; and the profit-vs-price grade (EPS growth vs price growth, about 3 years).
Shortlist: green, grade A or B, cash conversion at least 70% (or a financial), and no red flags.
"""
from __future__ import annotations

import datetime as dt
import logging
import math
import time
import warnings
from pathlib import Path

from scipy.optimize import brentq

from . import asset_quality, price_chart, screening
from . import profit_vs_price as pvp
from .models import dcf_factor

CYCLICAL = {"Energy", "Materials"}
FINANCIAL = {"Financials"}
NOT_VALUED = {"Real Estate"}
RATE = 0.10


def _growth_needed(eps, nc, price, cfg):
    if eps is None or eps <= 0:
        return None
    try:
        return brentq(lambda g: eps * dcf_factor(g, cfg, RATE) + nc - price, -0.6, 2.0)
    except ValueError:
        return None


def _signal(r, cfg):
    z = cfg["zones"]
    if r["sector"] in NOT_VALUED:
        return "grey", "Not valued"
    band = screening.growth_band(r.get("implied_growth"), z["growth_buy"], z)
    caps = (screening.caps(r["sector"] in CYCLICAL, bool(r.get("low_cash")), bool((r.get("asset_quality") or {}).get("flags")))
            if band == "BUY" else [])
    if caps:
        r["caps"] = caps
    label = {"NO EARNINGS": "No earnings", "SELL": "Expensive", "WATCH": "Watch", "HOLD": "Hold"}.get(band)
    return screening.colour(band, caps), label or ("Cheap – capped" if caps else "Cheap")


def finish(r: dict, eps_ttm, eps_5y, bvps, roe_5y, nc, cfg):
    """Common part: the sector rule, value, growth needed, signal."""
    price = r["price"]
    kind = "financial" if r["sector"] in FINANCIAL else "cyclical" if r["sector"] in CYCLICAL else "normal"
    bad = (r.get("asset_quality") or {}).get("bad_loans_ps") or 0.0   # nonaccrual loans the allowance doesn't cover
    eps, basis, _ = screening.earnings_basis(kind, eps_ttm, eps_5y, bvps, roe_5y, bad)
    if basis == screening.FINANCIAL:
        book, nc = bvps - bad, 0.0
        r["pb"], r["fair_pb"] = (price / book if book > 0 else None), roe_5y * dcf_factor(0.0, cfg, RATE)
        r["basis"] = ("financial: average of 12-month EPS and " + ("adjusted book (less uncovered bad loans)" if bad else "book value")
                      + " × 5-year ROE, no net cash")
    elif basis == screening.CYCLICAL:
        r["basis"] = "cyclical: average of 12-month and 5-year average EPS"
    else:
        r["basis"] = "12-month EPS"
    r["eps"] = eps
    r["nc"] = nc
    r["v0"] = eps * dcf_factor(0.0, cfg, RATE) + nc if eps is not None else None
    r["mos"] = 1 - price / r["v0"] if r.get("v0") and r["v0"] > 0 else None
    r["implied_growth"] = _growth_needed(eps, nc, price, cfg)
    r["pe"] = price / eps_ttm if eps_ttm and eps_ttm > 0 else None
    r["signal"], r["action"] = _signal(r, cfg)
    return r


def eps_today_basis(eps, net_income, shares_then, shares_now, splits):
    """A past year's diluted EPS on today's share basis. The SEC data restates some years for later splits and not
    others – and with two splits, sometimes for the first only. The share count behind that EPS figure (net income ÷ EPS,
    else the year's reported shares) shows which: of 'no split', 'the latest split', 'the latest two', ... the factor
    that brings it closest to today's count is the part not yet applied. Without either count, all the splits apply."""
    if not splits or eps is None:
        return eps
    basis = net_income / eps if net_income and eps and (net_income > 0) == (eps > 0) else shares_then
    candidates = [1.0]
    for ratio in reversed(splits):   # restated filings include the earlier splits first
        candidates.append(candidates[-1] * ratio)
    if not basis or not shares_now or basis <= 0:
        return eps / candidates[-1]
    best = min(candidates, key=lambda f: abs(math.log(shares_now / (basis * f))))
    return eps / best


def split_multiplier(shares_then, shares_now, factor):
    """The SEC data sometimes restates old per-share figures for a later split and sometimes not. If multiplying the old
    share count by the split factor brings it closer to today's count, the old figure is pre-split: return the factor
    (old per-share figures are divided by it). Otherwise it was already restated: return 1."""
    if factor == 1 or not shares_then or not shares_now:
        return factor if not shares_then else 1.0 if factor == 1 else factor
    return factor if abs(math.log(shares_now / (shares_then * factor))) < abs(math.log(shares_now / shares_then)) else 1.0


def _ratio(a, b):
    return a / b if a is not None and b not in (None, 0) else None


def evaluate_sec(entry: dict, s: dict, px: dict, cfg: dict) -> dict:
    """One row from the SEC summary (us_fundamentals.summarize) and prices: {"price", "date", "change_1y", "on(day)",
    "split_since(day)"}."""
    r = {**{k: entry[k] for k in ("ticker", "yahoo", "name", "sector", "industry", "indexes", "cik")}, "source": "SEC",
         "price": px["price"], "price_date": px["date"], "price_change_1y": px.get("change_1y"), "flags": []}
    shares, ttm, bal = s["shares"], s["ttm"], s["balance"]
    if not shares or not px["price"]:
        return dict(r, signal="grey", action="No data", flags=["no share count or price"])
    r["market_value_bn"] = px["price"] * shares / 1e9
    ni = ttm.get("net_income")
    eps_ttm = ni / shares if ni is not None else None
    annual = s["annual"]
    years = sorted(annual)
    eps_hist = [annual[y]["net_income"] / shares for y in years[-5:] if annual[y].get("net_income") is not None]
    roes = [_ratio(annual[y]["net_income"], annual[y]["equity"]) for y in years[-5:]]
    roes = [x for x in roes if x is not None]
    cfo = [annual[y]["ocf"] for y in years[-5:] if annual[y].get("ocf") is not None and annual[y].get("net_income")]
    prof = [annual[y]["net_income"] for y in years[-5:] if annual[y].get("ocf") is not None and annual[y].get("net_income")]
    r["cash_conversion"] = sum(cfo) / sum(prof) if prof and sum(prof) > 0 else None
    r["low_cash"] = r["sector"] not in FINANCIAL and r["cash_conversion"] is not None and r["cash_conversion"] < 0.70
    if ttm.get("ocf") is not None:
        r["fcf_yield"] = (ttm["ocf"] - (ttm.get("capex") or 0)) / (px["price"] * shares)
    r["roe"] = _ratio(ni, bal.get("equity"))
    ebitda = (ttm.get("operating_income") or 0) + (ttm.get("d_and_a") or 0) if ttm.get("operating_income") is not None else None
    r["debt_ebitda"] = _ratio(bal["debt"], ebitda) if ebitda and ebitda > 0 else None
    old = [y for y in years if s["ttm_end"] and (s["ttm_end"] - y).days >= 2.5 * 365 and annual[y].get("shares")]
    if old:
        raw = annual[old[-1]]["shares"]
        then = raw * split_multiplier(raw, shares, px["split_since"](old[-1].isoformat()))
        r["share_change_3y"] = shares / then - 1
    nc = (bal["cash_and_st"] - bal["debt"]) / shares
    bvps = bal["equity"] / shares if bal.get("equity") else None
    if r["sector"] in FINANCIAL:
        r["asset_quality"] = asset_quality.us(s.get("credit"), shares, cfg)
    finish(r, eps_ttm, sum(eps_hist) / len(eps_hist) if eps_hist else None, bvps,
           sum(roes) / len(roes) if roes else None, nc, cfg)
    # profit vs price: diluted EPS about three years back (split-adjusted) against the last twelve months
    eps_y = {y: annual[y]["eps"] for y in years if annual[y].get("eps") is not None}
    # the growth screen: up to 10 years of diluted EPS, each year split-adjusted to today's share count
    hist = sorted(eps_y)[-10:]
    splits_after = px.get("splits_since") or (lambda day: [])
    r["eps_annual"] = [eps_today_basis(eps_y[y], annual[y].get("net_income"), annual[y].get("shares"), shares, splits_after(y.isoformat()))
                       for y in hist]
    r["eps_years"] = [y.isoformat() for y in hist]
    r["cyclical"] = r["sector"] in CYCLICAL
    base = [y for y in eps_y if s["ttm_end"] and (s["ttm_end"] - y).days >= 1.5 * 365]
    if base and eps_ttm is not None:
        target = min(base, key=lambda y: abs((s["ttm_end"] - y).days - 3 * 365.25))
        if eps_y[target] <= 0:
            later = [y for y in base if y > target and eps_y[y] > 0]
            target = min(later) if later else target
        mult = split_multiplier(annual[target].get("shares"), shares, px["split_since"](target.isoformat()))
        p = pvp.evaluate({"source": "sec", "years": (s["ttm_end"] - target).days / 365.25, "price": px["price"],
                          "eps_then": eps_y[target] / mult, "eps_now": eps_ttm,
                          "price_then": px["on"](target.isoformat())})
        r["grade"], r["pe_change"] = p["grade"], p["pe_change"]
    r.setdefault("grade", "n/m")
    if not s["ttm_complete"]:
        r["flags"].append("latest year, not the last 12 months")
    if r.get("debt_ebitda") and r["debt_ebitda"] > 3:
        r["flags"].append("debt > 3× EBITDA")
    if r.get("share_change_3y") is not None and r["share_change_3y"] > 0.10:
        r["flags"].append(f"shares +{r['share_change_3y']*100:.0f}% in 3 years")
    if r["low_cash"]:
        r["flags"].append(f"cash conversion {r['cash_conversion']*100:.0f}%")
    r["flags"] += (r.get("asset_quality") or {}).get("flags", [])
    if r["indexes"] and (r["market_value_bn"] < 0.5 or (r.get("pe") is not None and r["pe"] < 1)):   # an index member cannot be this small or cheap
        r["flags"].append("data check: share count or earnings look wrong")
        r["signal"], r["action"] = "grey", "Data check"
    last_year = annual[years[-1]].get("net_income") if years else None
    avg5 = sum(eps_hist) / len(eps_hist) * shares if eps_hist else None
    if ni and last_year and avg5 and last_year > 0 and avg5 > 0 and ni > 2 * last_year and ni > 2 * avg5:
        r["flags"].append(f"profit ×{ni / last_year:.1f} on last year – one-off? check the filing")
    return r


def evaluate_yahoo(entry: dict, raw: dict, cfg: dict) -> dict:
    """Foreign filers (ASML, Arm, PDD …): the same test on Yahoo's figures."""
    r = {**{k: entry[k] for k in ("ticker", "yahoo", "name", "sector", "industry", "indexes", "cik")}, "source": "Yahoo",
         "price": raw.get("price"), "price_date": raw.get("price_date"), "price_change_1y": raw.get("price_change_1y"),
         "flags": [f"Yahoo figures – {entry['why']}" if entry.get("why") else "foreign filer – Yahoo figures"]}
    price, shares, fx = raw.get("price"), raw.get("shares"), raw.get("fx")
    if not price or not shares or not fx:
        return dict(r, signal="grey", action="No data")
    k = fx / shares
    r["market_value_bn"] = price * shares * (raw.get("usd") or 1) / 1e9
    eps = raw["profit_now"] * k if raw.get("profit_now") is not None else None
    nc = ((raw.get("cash") or 0) - (raw.get("debt") or 0)) * k
    if raw.get("ocf_ttm") is not None:
        r["fcf_yield"] = (raw["ocf_ttm"] + (raw.get("capex_ttm") or 0)) * k / price
    r["roe"] = raw.get("roe")
    finish(r, eps, None, None, None, nc, cfg)
    p = pvp.evaluate(raw)
    r["grade"], r["pe_change"] = p["grade"], p["pe_change"]
    return r


def rows_from_db(con, entries, cfg, today: dt.date, cache_dir: Path, log=print):
    """Every company's row: SEC figures from the database where they are complete and recent, Yahoo's otherwise
    (foreign filers and gaps in the SEC data, with the reason in the flags). Returns (rows sorted by growth needed, notes)."""
    from . import factsdb, growth_data  # noqa: PLC0415
    from .us_fundamentals import problem, summarize  # noqa: PLC0415
    rows, notes, via_yahoo = [], [], [e for e in entries if e["foreign"]]
    for e in entries:
        if e["foreign"]:
            continue
        facts = factsdb.load_facts(con, e["cik"])
        if "us-gaap" not in facts["facts"]:   # a foreign filer (20-F, IFRS)
            via_yahoo.append(e)
            continue
        px = factsdb.price_info(con, e["yahoo"])
        if not px:
            notes.append(f"{e['ticker']}: no price from Yahoo")
            continue
        try:
            summary = summarize(facts, today)
        except Exception as err:  # noqa: BLE001 - one odd filer must not stop the screen
            summary, why = None, f"SEC figures unreadable ({err.__class__.__name__})"
        else:
            why = problem(summary, today)
        if why:
            via_yahoo.append({**e, "why": why})
            continue
        rows.append(evaluate_sec(e, summary, px, cfg))
    raw = growth_data.collect(via_yahoo, {}, "us", cache_dir / f"foreign-{today}.json", workers=2, log=log)
    rows += [evaluate_yahoo(e, raw[e["ticker"]], cfg) for e in via_yahoo if e["ticker"] in raw]
    notes += [f"{e['ticker']}: no figures from the SEC or Yahoo" for e in via_yahoo if e["ticker"] not in raw]
    return sorted(rows, key=sort_key), notes


def shortlist(rows):
    """Green, grade A or B, healthy cash conversion, no red flags – one line per company (share classes such as GOOG and
    GOOGL share a CIK)."""
    seen = set()
    return [r for r in rows if r.get("signal") == "green" and r.get("grade") in ("A", "B")
            and not (r.get("cik") and (r["cik"] in seen or seen.add(r["cik"])))
            and (r["sector"] in FINANCIAL or (r.get("cash_conversion") or 0) >= 0.70 or r["source"] == "Yahoo")
            and not any(f.startswith(("debt", "shares +", "profit ×")) for f in r["flags"])
            and not (r.get("asset_quality") or {}).get("flags")]


def sort_key(r):
    g = r.get("implied_growth")
    return (g is None, g if g is not None else 0)


# ------------------------------------------------------------------------------------------------- company pages
US_SCREEN_TAIL = ("Insider ownership is shown (US companies have no promoter group), not flagged. EPS from SEC filings, "
                  "diluted and put on today's share basis. The shortlist, the near misses and every green signal have a page "
                  "with the working and up to 20 years of prices.")


def insiders(symbols: list[str]) -> dict[str, float]:
    """{Yahoo symbol: share of the company held by insiders} – only for the companies that get a page (one call each)."""
    import yfinance as yf  # noqa: PLC0415
    logging.getLogger("yfinance").setLevel(logging.CRITICAL)
    out = {}
    for sym in symbols:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                v = (yf.Ticker(sym).info or {}).get("heldPercentInsiders")
        except Exception:  # noqa: BLE001 - one missing figure must not stop the run
            v = None
        if v is not None:
            out[sym] = float(v)
        time.sleep(0.3)
    return out


def interesting(screen_rows: list[dict]) -> list[str]:
    """Shortlist, near misses and green signals."""
    return [r["ticker"] for r in screen_rows if r["tier"] or r["signal"] == "green"]


def value_lines_input(r: dict, cfg: dict, rate: float) -> dict:
    """What the growth model's price-chart lines need: the value with no growth, the buy level (the value at the green
    growth limit) and the sell level (at the red one), from the screen's own EPS and net cash."""
    z, eps, nc = cfg["zones"], r.get("eps"), r.get("nc") or 0.0
    if not eps or eps <= 0:
        return {"model": None, "price_ccy": "USD"}
    value = lambda g: eps * dcf_factor(g, cfg, rate) + nc  # noqa: E731
    return {"model": "growth", "price_ccy": "USD", "v0": r.get("v0"), "buy_level": value(z["growth_buy"]),
            "call_level": value(z["growth_sell"]), "growth_buy": z["growth_buy"]}


def page_charts(us_rows: list[dict], tickers: list[str], con, cfg: dict, years: int) -> dict:
    """{ticker: price-chart data} for the companies with a page: up to `years` of prices from `con` (the price-history
    database) with the growth model's value lines."""
    by_t = {r["ticker"]: r for r in us_rows}
    out = {}
    for t in tickers:
        chart = price_chart.payload(con, by_t[t]["yahoo"], value_lines_input(by_t[t], cfg, RATE), {"period": {}}, long_years=years)
        if chart:
            chart["max_range"] = True
            out[t] = chart
    return out

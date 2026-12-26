"""Page data for the quick screens: the S&P 500 / Nasdaq-100 screen with its company pages, and the miners screen.

    us_screen(rows, as_of, in_files, notes, cfg, screen_rows, pages, backtest)  → UsScreenPage
    us_company(row, screen_row, cfg, as_of, chart_path)                         → UsCompanyPage
    miners_screen(rows, title, as_of, etfs, in_files, missing)                  → MinersScreenPage
    write_us(...), write_miners(...)                                            → the files, written

Takes the screens' own rows (us_screen.py, miner_screen.py).
"""
from __future__ import annotations

import datetime as dt
import statistics

from .. import miner_screen, price_chart, us_screen
from ..models import dcf_factor
from . import out, schema
from .lists import backtest, growth_screen, signal_counts

US_FOLDER = "us-screen"


# ------------------------------------------------------------------------------------------------- US screen
def us_row(r: dict, in_files: set, pages: frozenset) -> dict:
    aq = r.get("asset_quality") or {}
    return {
        "ticker": r["ticker"], "name": r["name"], "yahoo": r.get("yahoo") or r["ticker"], "cik": r.get("cik"),
        "sector": r.get("sector") or "", "industry": r.get("industry") or "", "indexes": list(r.get("indexes") or []),
        "signal": r.get("signal") or "grey", "action": r.get("action") or "", "implied_growth": r.get("implied_growth"),
        "price": r.get("price"), "price_date": str(r.get("price_date") or ""), "price_change_1y": r.get("price_change_1y"),
        "market_value_bn": r.get("market_value_bn"), "eps": r.get("eps"), "basis": r.get("basis") or "",
        "nc": r.get("nc"), "v0": r.get("v0"), "mos": r.get("mos"), "pe": r.get("pe"), "roe": r.get("roe"),
        "cash_conversion": r.get("cash_conversion"), "pb": r.get("pb"), "fair_pb": r.get("fair_pb"),
        "nonaccrual": aq.get("nonaccrual"), "nco_rate": aq.get("nco_rate"), "fcf_yield": r.get("fcf_yield"),
        "debt_ebitda": r.get("debt_ebitda"), "share_change_3y": r.get("share_change_3y"), "grade": r.get("grade", "n/m"),
        "flags": list(r.get("flags") or []), "source": r.get("source") or "SEC", "in_files": r["ticker"] in in_files,
        "page": f"{US_FOLDER}/{r['ticker']}" if r["ticker"] in pages else None,
    }


def sectors(rows: list[dict]) -> list[dict]:
    """Median growth needed by sector, cheapest first (sectors with no figure last)."""
    out_ = []
    for sector in sorted({r["sector"] for r in rows if r.get("sector")}):
        mine = [r for r in rows if r.get("sector") == sector]
        gs = [r["implied_growth"] for r in mine if r.get("implied_growth") is not None]
        out_.append({"sector": sector, "n": len(mine), "green": sum(1 for r in mine if r.get("signal") == "green"),
                     "median_growth": statistics.median(gs) if gs else None})
    return sorted(out_, key=lambda s: (s["median_growth"] is None, s["median_growth"] or 0))


def us_screen_page(rows: list[dict], as_of: dt.date, in_files: set, notes: list[str], cfg: dict, screen_rows=None,
                   pages=frozenset(), backtest_results=None) -> dict:
    link = lambda t: f"{US_FOLDER}/{t}" if t in pages else None  # noqa: E731
    screen = (growth_screen(screen_rows, cfg, key="us_growth_screen", owners="Insiders", link=link, panel=True,
                            list_name="S&P 500 / Nasdaq-100", tail=us_screen.US_SCREEN_TAIL) if screen_rows else None)
    return {
        "schema": out.SCHEMA_VERSION, "kind": "us-screen", "title": "S&P 500 and Nasdaq-100 – quick screen",
        "as_of": as_of, "counts": signal_counts(rows), "dcf_factor": dcf_factor(0.0, cfg, us_screen.RATE),
        "cheapest": [r["ticker"] for r in us_screen.shortlist(rows)], "sectors": sectors(rows),
        "rows": [us_row(r, in_files, pages) for r in rows], "screen": screen,
        "backtest": backtest(backtest_results, cfg, "S&P 500", link, panel=True) if screen and backtest_results else None,
        "notes": list(notes),
    }


def us_company_page(r: dict, sr: dict, cfg: dict, as_of: dt.date, in_files: set, pages: frozenset,
                    chart_path: str | None) -> dict:
    from .lists import screen_row  # noqa: PLC0415
    s = cfg["us_growth_screen"]
    years = [str(y)[:4] for y in (r.get("eps_years") or [])]
    eps = r.get("eps_annual") or []
    pairs = [(y, e) for y, e in zip(years[-len(eps):], eps) if e is not None]
    return {
        "schema": out.SCHEMA_VERSION, "kind": "us-company", "as_of": as_of, "row": us_row(r, in_files, pages),
        "screen": screen_row(sr, link=None, shown=True),
        "screen_rules": {"min_eps_cagr": s["min_eps_cagr"], "min_return": s["min_return"], "years": s["years"]},
        "eps_history": ({"years": [y for y, _ in pairs], "eps": [e for _, e in pairs], "cash_conversion": [None] * len(pairs)}
                        if len(pairs) >= 2 else None),
        "green_growth": cfg["zones"]["growth_buy"],
        "sec_url": (f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={r['cik']}&type=10-K"
                    if r.get("cik") else None),
        "yahoo_url": f"https://finance.yahoo.com/quote/{r.get('yahoo') or r['ticker']}",
        "chart": chart_path,
    }


def write_us(rows, as_of, in_files, notes, cfg, screen_rows=None, pages=frozenset(), backtest_results=None,
             charts: dict | None = None) -> list:
    """us-screen.json, and us-screen/<ticker>.json (+ .chart.json) for each company with a page."""
    pages = frozenset(pages)
    written = [out.write(us_screen_page(rows, as_of, in_files, notes, cfg, screen_rows, pages, backtest_results),
                         "us-screen.json", schema.UsScreenPage)]
    out.replace_folder(US_FOLDER)
    by_t, by_s = {r["ticker"]: r for r in rows}, {r["ticker"]: r for r in screen_rows or []}
    for t in sorted(pages):
        if t not in by_t or t not in by_s:
            continue
        chart = (charts or {}).get(t)
        chart_path = f"{US_FOLDER}/{t}.chart.json" if chart else None
        if chart:
            written.append(out.write(chart_page(chart), chart_path, schema.PriceChart))
        written.append(out.write(us_company_page(by_t[t], by_s[t], cfg, as_of, in_files, pages, chart_path),
                                 f"{US_FOLDER}/{t}.json", schema.UsCompanyPage))
    return written


def chart_page(chart: dict) -> dict:
    """A price chart's file: its data, and the two lines under it in words (the price against its averages, the value lines)."""
    caption = price_chart.caption(chart)
    if not chart["same_currency"]:
        caption += f" · chart in {chart['currency']}, valuation in another currency – value lines left off"
    values = " · ".join(f"{v['label']} {v['price']:,.2f}" for v in chart["values"]) or None
    return {"schema": out.SCHEMA_VERSION, "kind": "chart", "caption": caption, "values_line": values, "data": chart}


# ------------------------------------------------------------------------------------------------- miners screen
def miner_row(r: dict, in_files: set) -> dict:
    return {
        "ticker": r["ticker"], "name": r["name"], "yahoo": r.get("yahoo") or r["ticker"], "signal": r["signal"],
        "action": r.get("action") or "", "mos": r.get("mos"), "metals": list(r.get("metals") or []),
        "etfs": list(r.get("etfs") or []), "stage": r.get("stage") or "", "period": str(r.get("period") or ""),
        "price": r.get("price"), "price_date": str(r.get("price_date") or ""), "price_change_1y": r.get("price_change_1y"),
        "currency": r.get("currency") or "", "market_value_usd": r.get("market_value_usd"), "v12": r.get("v12"),
        "v15": r.get("v15"), "p_ocf": r.get("p_ocf"), "fcf_yield": r.get("fcf_yield"), "ev_ebitda": r.get("ev_ebitda"),
        "pb": r.get("pb"), "net_cash_share": r.get("net_cash_share"), "grade": r.get("grade", "n/m"),
        "flags": list(r.get("flags") or []), "in_list": r.get("in_list") or None, "in_files": r["ticker"] in in_files,
    }


def miners_screen_page(rows: list[dict], title: str, as_of: dt.date, etfs: list[str], in_files: set,
                       missing: list[str]) -> dict:
    return {
        "schema": out.SCHEMA_VERSION, "kind": "miners-screen", "title": f"{title} – quick screen", "as_of": as_of,
        "etfs": [e for e in etfs if not e.endswith(" list")], "counts": signal_counts(rows),
        "shortlist": [r["ticker"] for r in miner_screen.shortlist(rows)], "rows": [miner_row(r, in_files) for r in rows],
        "missing": list(missing),
    }


def write_miners(rows, title, as_of, etfs, in_files, missing, name: str = "miners"):
    """<name>-screen.json, shown at /<name>-screen."""
    return out.write(miners_screen_page(rows, title, as_of, etfs, in_files, missing), f"{name}-screen.json",
                     schema.MinersScreenPage)

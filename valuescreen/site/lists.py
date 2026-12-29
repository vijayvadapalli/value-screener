"""Page data for a list report (core, tech, oil, miners, watchlist, Nifty 50, Midcap 150) and its company pages.

    list_page(...)     → ListPage: the summary table, the screens, the backtest, the buy zone, markets, look-throughs
    company_page(...)  → CompanyPage: one company's verdict, cards, figures, working, charts' data and notes
    write_list(...)    → web/data/lists/<list>.json and web/data/lists/<list>/<ticker>.json (+ .chart.json)
    write_embedded(...) → <folder>/<pages>/<ticker>.json (company and chart in one file) and the file that draws
                          them, for a page outside the site (portfolio-manager's holding pages)

Takes what a list run (cli.py) hands it: the results and a parts.ReportExtras. Links to a company are the app's
routes, site-root relative and without an extension: "core/FNV", "us-screen/AAPL".
"""
from __future__ import annotations

import shutil
from pathlib import Path

from .. import kinds
from .. import growth_screen as G
from .. import profit_vs_price as pvp
from .. import style as S
from ..fmt import price_date
from ..wording import (GROWTH_NOTE, RULES_NOTE, calc_steps, headline, key_figures, kpi_cards, list_title, npa_summary,
                       worked_example)
from . import out, schema
from .parts import (GRADE_ORDER, INDIA_SCREEN_TAIL, PROMOTER_NOTE, backtest_data, backtest_quality_note, funnel_steps,
                    panel_rules, quality_text, rule_word, screen_quality, screener_url, skipped_note, state_owned_line,
                    short_action)

TONES = {S.SIGNAL["green"]: "green", S.SIGNAL["blue"]: "blue", S.SIGNAL["red"]: "red", S.PRICE: "price"}


def signal_counts(rows) -> dict:
    return {s: sum(1 for r in rows if (r.get("signal") or "grey") == s) for s in ("green", "blue", "red", "grey")}


def _tier(t) -> str:
    return t if t in ("shortlist", "near miss") else ""


# ------------------------------------------------------------------------------------------------- summary table
def summary_row(r: dict, p: dict | None, previous: dict, cfg: dict) -> dict:
    value, basis = kinds.of(r["model"]).value_cell(r)
    assumes, assumes_sort = kinds.of(r["model"]).assumes_cell(r)
    prev = previous.get(r["ticker"], {})
    growth = None
    if r["model"] == "growth":
        growth = {"v0": r.get("v0"), "v10": r.get("v10"), "v20": r.get("v20"), "implied_growth": r.get("implied_growth"),
                  "previous_implied_growth": prev.get("implied_growth"), "pe": r.get("pe") or None,
                  "quality": quality_text(r), "market_value_usd_bn": r.get("market_value_usd_bn")}
    return {
        "ticker": r["ticker"], "display_ticker": r["display_ticker"], "name": r["name"], "sector": r.get("sector") or "",
        "model": r["model"], "model_label": kinds.of(r["model"]).label, "price": r["price"], "price_ccy": r["price_ccy"],
        "price_date": price_date(r), "price_late": bool(r.get("price_undated") or (r.get("price_age_days") or 0) > 7),
        "value": out.rich(value), "value_basis": out.rich(basis), "value_low": r.get("v_low"),
        "margin_of_safety": r.get("margin_of_safety"), "previous_margin_of_safety": prev.get("margin_of_safety"),
        "buy_level": r.get("buy_level"), "add_level": r.get("add_level"), "signal": r["signal"], "action": r["action"],
        "action_short": short_action(r["action"]), "headline": out.rich(headline(r, cfg)),
        "signal_caps": list(r.get("signal_caps") or []), "assumes": out.rich(assumes), "assumes_sort": assumes_sort,
        "tier": r.get("tier") or None, "grade": p["grade"] if p else "n/m",
        "pe_change": p and p.get("pe_change"), "profit_growth": p and p.get("profit_growth"),
        "price_growth": p and p.get("price_growth"), "roe": p and p.get("roe"),
        "flags": list(r.get("flags") or []), "npa": npa_summary(r), "growth": growth,
    }


# ------------------------------------------------------------------------------------------------- screens
def screen_row(r: dict, link, shown: bool) -> dict:
    return {
        "ticker": r["ticker"], "name": r["name"], "link": link(r["ticker"]) if link else None, "tier": _tier(r.get("tier")),
        "missed": list(r.get("missed") or []), "guards": list(r.get("guards") or []), "flags": list(r.get("flags") or []),
        "shown": shown, "price": r["price"], "eps": r.get("eps"), "nc": r.get("nc"), "pe": r.get("pe"),
        "pe_trailing": r.get("pe_trailing"), "eps_cagr_5y": r.get("eps_cagr_5y"), "eps_cagr_3y": r.get("eps_cagr_3y"),
        "every_year_positive": bool(r.get("every_year_positive")), "growth_needed": r.get("growth_needed"),
        "expected_return": r.get("expected_return"), "assumed_growth": r.get("assumed_growth"),
        "promoters": r.get("promoters"), "pledged": r.get("pledged"), "state_owned": bool(r.get("state_owned")),
        "cyclical": bool(r.get("cyclical")), "financial": bool(r.get("financial")), "extra": r.get("extra"),
        "roe": r.get("roe"), "de": r.get("de"), "quality": screen_quality(r), "signal": r["signal"],
        "action": r["action"],
    }


def growth_screen(rows: list[dict], cfg: dict, key: str = "growth_screen", owners: str = "Promoters", link=None,
                  panel: bool = False, list_name: str = "Midcap 150", title: str | None = None, tail: str | None = None) -> dict:
    s = cfg[key]
    market = "us" if key == "us_growth_screen" else "india"
    word = rule_word(s, market, rows)
    shown = {r["ticker"] for r in G.apply_filters(rows, s)}
    if tail is None:
        tail = INDIA_SCREEN_TAIL.format(min_promoter=s.get("min_promoter", 0) * 100)
    return {
        "market": market, "title": title, "list_name": list_name, "owners_label": owners, "rules_word": word,
        "tail": out.rich(tail), "min_cash_conversion": s.get("min_cash_conversion"), "has_panel": panel, "rows": [screen_row(r, link, r["ticker"] in shown) for r in rows],
        "funnel": [{"label": label, "n": n} for label, n in funnel_steps(rows, s)],
        "panel_rules": panel_rules(rows, s, market, word),
    }


def resource_screen(rows: list[dict], cfg: dict) -> dict:
    s = cfg["resource_screen"]
    keep = ("ticker", "name", "model", "price", "price_ccy", "fair", "stress_value", "pnav", "volume_growth", "sales_growth",
            "metal", "metal_growth", "expected_return", "signal", "action")
    return {"metal_drop": s["metal_drop"], "min_volume_growth": s["min_volume_growth"], "min_return": s["min_return"],
            "years": s["years"], "max_cost_ratio": s["max_cost_ratio"],
            "rows": [{**{k: r.get(k) for k in keep}, "tier": _tier(r.get("tier")), "missed": list(r.get("missed") or []),
                      "guards": list(r.get("guards") or []), "flags": list(r.get("flags") or [])} for r in rows]}


def _pick(r: dict, link) -> dict:
    return {"ticker": r["ticker"], "name": r["name"], "link": link(r["ticker"]) if link else None, "pe": r["pe"],
            "last_fy": str(r.get("last_fy") or ""), "eps_cagr_5y": r.get("eps_cagr_5y"), "eps_cagr_3y": r.get("eps_cagr_3y"),
            "growth_years": int(r.get("growth_years") or 0), "expected_return": r.get("expected_return"),
            "total_return": r.get("total_return"), "price_return": r.get("price_return")}


def backtest(results: list[dict] | None, cfg: dict, index_name: str, link=None, panel: bool = False,
             promoter_note: bool = False) -> dict | None:
    """The growth screen on past dates (backtest.py), at the default rules; with the panel, what it needs to re-pick."""
    if not results:
        return None
    first = results[0]
    ret = first.get("ret", "total_return")
    end = lambda x: {"ticker": x["ticker"], "ret": x.get(ret)} if x else None  # noqa: E731
    starts = []
    for b in results:
        w = b.get("without_quality")
        starts.append({
            "start": b["start"], "years": b["years"], "screened": b["screened"], "picks": [_pick(r, link) for r in b["picks"]],
            "picks_return": b.get("picks_ret", b.get("picks_total")), "all_return": b.get("all_ret", b.get("all_total")),
            "all_median": b.get("all_ret_median", b.get("all_total_median")), "index_return": b.get("index_price"),
            "best": end(b.get("best")), "worst": end(b.get("worst")) if len(b["picks"]) > 1 else None,
            "without_quality_picks": len(w["picks"]) if w else None, "without_quality_return": w["ret"] if w else None,
            "note": skipped_note(b), "no_statements": list(b.get("no_statements") or []),
        })
    cv = next((b["curve"] for b in results if b.get("curve")), None)
    curve = ({k: cv[k] for k in ("start", "days", "picks", "all", "index", "n_picks", "n_all")} if cv else None)
    key = first.get("rules", "growth_screen")
    notes = [x for x in (PROMOTER_NOTE if promoter_note else "", backtest_quality_note(results)) if x]
    so = "" if not first.get("dividends", True) else state_owned_line(results, ret)
    return {"index_name": index_name, "dividends": bool(first.get("dividends", True)),
            "notes": [out.rich(x) for x in notes], "default_notes": [out.rich(so)] if so else [],
            "rules": {k: cfg[key][k] for k in ("max_pe", "min_eps_cagr", "min_return", "years")}, "starts": starts,
            "curve": curve,
            "panel": backtest_panel(results, cfg, link) if panel else None}


def backtest_panel(results: list[dict], cfg: dict, link) -> dict:
    """The panel's backtest data (parts.backtest_data), every field named and present."""
    d = backtest_data(results, cfg, link or (lambda t: None))

    def row(r: dict) -> dict:
        return {"ticker": r["t"], "price": r["price"], "eps": r["eps"], "pe": r["pe"], "eps_cagr_5y": r["c5"],
                "eps_cagr_3y": r["c3"], "nc": r.get("nc") or 0.0, "promoters": r.get("prom"), "state_owned": bool(r.get("so")),
                "cyclical": bool(r.get("cyc")), "financial": bool(r.get("fin")), "roe": r.get("roe"), "de": r.get("de"),
                "short_history": bool(r.get("short")), "total_return": r["ret"], "price_return": r.get("pr"),
                "last_fy": str(r["lfy"])}

    starts = [{"start": b["start"], "years": st["years"], "screened": st["n"], "all_return": st["all"], "all_median": st["median"],
               "screened_no_cyclicals": st["n_nocyc"], "all_return_no_cyclicals": st["all_nocyc"],
               "all_median_no_cyclicals": st["median_nocyc"], "index_return": st["index"], "note": st["note"],
               "rows": [row(r) for r in st["rows"]]} for b, st in zip(results, d["starts"])]
    return {"years": d["years"], "names": d["names"], "links": d["links"], "starts": starts}


def buy_zone(rows: list[dict], decisions: list[dict], cfg: dict, private: bool = False) -> dict:
    from .. import buy_zone as bz  # noqa: PLC0415
    s = bz.settings(cfg)
    keep = ("ticker", "display_ticker", "name", "signal", "price", "currency", "support", "support_source", "distance",
            "rsi", "met", "missing")
    shown = decisions if private else [d for d in decisions if d["public"]]
    return {"near_support": s["near_support"], "max_rsi": s["max_rsi"],
            "rows": [{**{k: r.get(k) for k in keep}, "value_ok": r["conditions"]["value"],
                      "support_ok": r["conditions"]["support"], "rsi_ok": r["conditions"]["rsi"],
                      "support_source": r.get("support_source") or "", "currency": r.get("currency") or ""}
                     for r in rows if r["met"] >= 2],
            "decisions": [{k: d[k] for k in ("date", "ticker", "decision", "note", "price")} for d in shown]}


def market_row(r: dict, chart_path: str | None) -> dict:
    keep = ("ticker", "name", "price", "chg_1w", "chg_1m", "chg_1y", "vs50", "vs200", "rsi", "low52", "high52")
    return {**{k: r.get(k) for k in keep}, "unit": r.get("unit") or r.get("currency") or "", "date": str(r.get("date") or ""),
            "note": r.get("note") or "", "chart": chart_path}


def lookthrough(name: str, lt: dict) -> dict:
    return {"etf": name, "coverage_weight": lt.get("coverage_weight"), "ratio_lo": lt.get("ratio_lo"),
            "ratio_hi": lt.get("ratio_hi"),
            "holdings": [{"ticker": h["ticker"], "name": h.get("name", ""), "weight": h["weight"], "valued": bool(h["valued"]),
                          "coverage_lo": h.get("coverage_lo") if h["valued"] else None,
                          "coverage_hi": h.get("coverage_hi") if h["valued"] else None} for h in lt["rows"]]}


# ------------------------------------------------------------------------------------------------- company page
def _cards(r: dict) -> list[dict]:
    return [{"label": label, "value": out.rich(value), "caption": out.rich(caption), "tone": TONES.get(colour, "grey")}
            for label, value, caption, colour in kpi_cards(r)]


def _price_cases(r: dict) -> list[dict]:
    tables = []
    for t in r.get("price_cases") or []:
        heads = ([f"{r['mult_lo']}x", f"{r['mult_hi']}x", f"{r['sell_multiple']}x sell"] if t["kind"] == "multiples"
                 else ["NAV / share", "Price ÷ NAV"])
        tables.append({"metal": t["metal"], "unit": "lb" if t["metal"] in ("uranium", "copper") else "oz", "kind": t["kind"],
                       "headers": heads, "rows": [{"price": x["price"], "spot": bool(x["spot"]), "change": x["change"], "values": list(x["values"]),
                                                   "price_to_nav": (r["price"] / x["values"][0] if t["kind"] == "nav"
                                                                    and x["values"][0] > 0 else None)}
                                                  for x in t["rows"]], "note": t.get("note") or ""})
    return tables


def _forward(r: dict) -> dict | None:
    years = r.get("forward") or []
    if not years:
        return None
    return {
        "multiples": [r["mult_lo"], r["mult_hi"], r["sell_multiple"]], "trailing_oe": r.get("oe"),
        "trailing_values": [r.get("v_low"), r.get("v_high"), r.get("v_sell")], "trailing_pe": r.get("pe"),
        "years": [{"year": str(y["year"]), "oe_ps": y["oe_ps"], "values": list(y["values"]), "pe": y.get("pe"),
                   "basis": y.get("basis") or "", "oe_m": y["oe_m"], "pre_tax": y["pre_tax"], "tax": y["tax"],
                   "lines": [{"name": x["name"], "amount": x["amount"], "taxed": bool(x["taxed"])} for x in y["lines"]]}
                  for y in years],
        "consensus": [{"year": str(x["year"]), "eps_pc": x["eps_pc"], "eps": x["eps"], "currency": x.get("currency") or "",
                       "analysts": x.get("analysts"), "low": x.get("low"), "high": x.get("high"),
                       "source": x.get("source") or "", "date": str(x.get("date") or ""), "pe": x.get("pe")}
                      for x in r.get("consensus") or []],
        "checks": list(r.get("forward_checks") or []), "currency": r.get("currency") or "",
    }


def _profit_vs_price(p: dict | None) -> dict | None:
    if not p:
        return None
    keep = ("sales_growth", "profit_growth", "eps_then", "eps_now", "profit_then", "profit_now", "price_growth",
            "price_change_1y", "pe_change", "pe_now", "roe", "base_label", "latest_label", "years")
    return {**{k: p.get(k) for k in keep}, "grade": p["grade"], "comment": out.rich(pvp.comment(p)),
            "source": p.get("source"), "source_label": pvp.SOURCE_LABEL.get(p.get("source"), "Yahoo Finance statements"),
            "page": p.get("page") or None, "report_ccy": p.get("report_ccy") or "",
            "unit": "cr" if p.get("source") == "screener" else "m"}


def _eps_history(r: dict) -> dict | None:
    """Nifty v2 companies: EPS by year with cash conversion – the series the EPS chart draws."""
    if not r.get("v2"):
        return None
    raw = r.get("eps_annual") or []
    labels = (r.get("eps_years") or [str(i) for i in range(len(raw))])[-len(raw):]
    pairs = [(str(y), e) for y, e in zip(labels, raw) if e is not None]
    if len(pairs) < 2:
        return None
    cfo, profit = r.get("cfo_annual") or [], r.get("profit_annual") or []
    n = min(len(cfo), len(profit), len(pairs))
    conv = [None] * (len(pairs) - n) + [a / p if p > 0 else None for a, p in zip(cfo[-n:], profit[-n:])] if n else [None] * len(pairs)
    return {"years": [y for y, _ in pairs], "eps": [e for _, e in pairs], "cash_conversion": conv}


def _heat(r: dict, c: dict, cfg: dict) -> dict | None:
    grid = kinds.of(r["model"]).heat_grid(r, c, cfg)
    if not grid:
        return None
    title, rows, cols, values = grid
    price = r["price"]
    return {"title": title, "rows": [str(x) for x in rows], "cols": [str(x) for x in cols],
            "values": [[None if v is None else float(v) for v in row] for row in values],
            "gaps": [[None if v is None or not price else float(v) / price - 1 for v in row] for row in values]}


def company_page(r: dict, c: dict, cfg: dict, p: dict | None, neighbours: tuple, tech: dict | None, list_name: str,
                 chart_path: str | None) -> dict:
    notes = (([f"STALE: {r['stale_reason']}"] if r.get("stale_reason") else []) + [str(x) for x in c.get("assumptions", [])]
             + [str(x) for x in c.get("notes", [])])
    if r.get("signal_caps"):
        notes.append("Signal capped at blue: " + ", ".join(r["signal_caps"]) + ".")
    example = worked_example(r, c)
    return {
        "schema": out.SCHEMA_VERSION, "kind": "company", "list": list_name, "list_title": list_title(list_name),
        "as_of": cfg["as_of"], "ticker": r["ticker"], "display_ticker": r["display_ticker"], "name": r["name"],
        "model": r["model"], "model_label": kinds.of(r["model"]).label, "tier": r.get("tier") or None,
        "signal": r["signal"], "action": r["action"],
        "meta": {"period": str(r.get("period") or ""), "period_end": str(r.get("period_end") or ""),
                 "period_reported": str(r["period_reported"]) if r.get("period_reported") else None,
                 "price_date": price_date(r), "price_source": r.get("price_source") or ""},
        "screener_url": screener_url(c), "flags": list(r.get("flags") or []), "cards": _cards(r),
        "headline": out.rich(headline(r, cfg)),
        "band": [{"label": label, "value": v, "kind": kind} for label, v, kind in kinds.of(r["model"]).band_points(r) if v is not None],
        "price": r["price"], "price_ccy": r["price_ccy"], "heat": _heat(r, c, cfg),
        "curve": kinds.of(r["model"]).curve_data(r, c, cfg), "extra": kinds.of(r["model"]).extra_data(r),
        "eps_history": _eps_history(r),
        "figures": [{"label": out.rich(k), "value": out.rich(v), "bold": bool(b)} for k, v, b in key_figures(r)],
        "price_cases": _price_cases(r), "forward": _forward(r),
        "steps": [out.rich(x) for x in calc_steps(r, c)], "example": out.rich(example) if example else None,
        "before_buying": (tech or {}).get("note") or None, "profit_vs_price": _profit_vs_price(p),
        "notes": notes, "sources": [str(x) for x in c.get("sources", [])],
        "neighbours": {"previous": neighbours[0], "next": neighbours[1]}, "chart": chart_path,
    }


# ------------------------------------------------------------------------------------------------- the list page
def list_page(list_name: str, results: dict, cfg: dict, profit_rows: list[dict], x, title: str | None = None,
              market_charts: dict | None = None) -> dict:
    """`x`: the run's parts.ReportExtras."""
    title = title or list_title(list_name)
    ordered = sorted(results.values(), key=lambda r: r["display_ticker"])
    profit = {p["ticker"]: p for p in profit_rows}
    link = lambda t: f"{list_name}/{t}"  # noqa: E731
    key = x.screen_style.get("key", "growth_screen")
    screen = None
    if x.screen_rows:
        screen = growth_screen(x.screen_rows, cfg, key=key, owners=x.screen_style.get("owners", "Promoters"), link=link,
                               panel=bool(x.screen_style.get("panel")), list_name=x.screen_style.get("list_name", title),
                               title=x.screen_style.get("title"), tail=x.screen_style.get("tail"))
    tickers = [r["ticker"] for r in ordered]
    sp = cfg["spot"]
    return {
        "schema": out.SCHEMA_VERSION, "kind": "list", "list": list_name, "title": title, "as_of": cfg["as_of"],
        "spot": None if x.hide_spot else {k: sp[k] for k in ("gold", "silver", "copper", "uranium")},
        "previous_run": (x.previous or {}).get("_date"),
        "counts": signal_counts(ordered),
        "grades": {g: sum(1 for t in tickers if profit.get(t, {}).get("grade", "n/m") == g) for g in GRADE_ORDER},
        "tabbed": bool(x.screen_rows) and key == "growth_screen", "company_pages": True,
        "companies": [summary_row(r, profit.get(r["ticker"]), x.previous or {}, cfg) for r in ordered],
        "screen": screen,
        "resource_screen": resource_screen(x.resource_rows, cfg) if x.resource_rows else None,
        "peers": x.peers,
        "backtest": backtest(x.backtest, cfg, x.index_name, link, panel=bool(x.screen_style.get("panel")),
                             promoter_note=key == "growth_screen" and bool(x.screen_rows)
                             and G.promoter_rule(cfg[key], x.screen_rows)),
        "buy_zone": buy_zone(x.buy_zone, x.decisions, cfg) if x.buy_zone is not None else None,
        "markets": [market_row(m, (market_charts or {}).get(m["ticker"])) for m in x.market_rows or []],
        "etf_lookthroughs": [lookthrough(name, lt) for name, lt, _ in x.lookthroughs],
        "scenario_grids": list(x.scenario_grids),
        "rules_note": out.rich(RULES_NOTE), "growth_note": out.rich(GROWTH_NOTE), "log": [str(s) for s in x.log_lines],
    }


def write_list(list_name: str, results: dict, companies: dict, cfg: dict, profit_rows: list[dict], x,
               title: str | None = None) -> list:
    """lists/<list>.json, then lists/<list>/<ticker>.json and its .chart.json for every company, and a chart file for
    each market."""
    from .screens import chart_page  # noqa: PLC0415
    folder = f"lists/{list_name}"
    out.replace_folder(folder)
    written = []
    market_charts = {}
    for m in x.market_rows or []:
        if m.get("chart"):
            path = f"{folder}/M-{m['ticker']}.chart.json"
            written.append(out.write(chart_page(m["chart"]), path, schema.PriceChart))
            market_charts[m["ticker"]] = path
    written.insert(0, out.write(list_page(list_name, results, cfg, profit_rows, x, title, market_charts),
                                f"{folder}.json", schema.ListPage))
    ordered = sorted(results.values(), key=lambda r: r["display_ticker"])
    tickers = [r["ticker"] for r in ordered]
    profit = {p["ticker"]: p for p in profit_rows}
    for i, r in enumerate(ordered):
        t = r["ticker"]
        chart = (x.price_charts or {}).get(t)
        chart_path = f"{folder}/{t}.chart.json" if chart else None
        if chart:
            written.append(out.write(chart_page(chart), chart_path, schema.PriceChart))
        neighbours = (tickers[i - 1] if i else None, tickers[i + 1] if i + 1 < len(tickers) else None)
        written.append(out.write(company_page(r, companies[t], cfg, profit.get(t), neighbours, (x.tech or {}).get(t),
                                              list_name, chart_path), f"{folder}/{t}.json", schema.CompanyPage))
    return written


# ------------------------------------------------------------------------------------------------- for other projects
EMBED_FILE = Path(__file__).resolve().parents[1] / "embed" / "vs-company.js"   # built by web/: npm run build:embed


def write_embedded(results: dict, companies: dict, cfg: dict, profit_rows: list[dict], x, list_name: str | None,
                   folder: Path, pages: str) -> list:
    """<folder>/<pages>/<ticker>.json – an EmbeddedCompany: the company page with its price chart inside – for every
    company, and <folder>/assets/vs-company.js, which draws them (web/src/embed/main.ts). For
    `valuescreen run --tickers … --pages <pages> --out <folder>`; nothing goes into web/data/."""
    from .screens import chart_page  # noqa: PLC0415
    folder = Path(folder)
    out.replace_folder(pages, root=folder)
    profit = {p["ticker"]: p for p in profit_rows}
    written = []
    for r in sorted(results.values(), key=lambda r: r["display_ticker"]):
        t = r["ticker"]
        chart = (x.price_charts or {}).get(t)
        page = company_page(r, companies[t], cfg, profit.get(t), (None, None), (x.tech or {}).get(t),
                            list_name or "companies", None)
        written.append(out.write({"schema": out.SCHEMA_VERSION, "kind": "embedded-company", "page": page,
                                  "chart": chart_page(chart) if chart else None},
                                 f"{pages}/{t}.json", schema.EmbeddedCompany, root=folder))
    (folder / "assets").mkdir(parents=True, exist_ok=True)
    written.append(Path(shutil.copy2(EMBED_FILE, folder / "assets" / EMBED_FILE.name)))
    return written

"""Peer comparison for miners: each list's miners side by side with the measures mining investors rank them by.

Groups – a company is compared only with its own kind:
    gold, silver, copper and uranium producers (by the company file's `sector`), royalty and streaming companies
    (gold-equivalent), developers (price ÷ NAV) and physical holders (price ÷ NAV).
Measures, all in US$ at today's spot:
    EV                    market value less net cash (the file's balance)
    production            a year's output from `metals:` (units × per_year), every metal turned into the group's
                          main metal at spot – gold-equivalent ounces for gold producers and royalties, silver-
                          equivalent for silver, copper-equivalent pounds for copper, pounds U3O8 for uranium
    reserves              proven + probable from `reserves:`, turned the same way; a company that states only its
                          reserve life gets life × a year's output (marked); none on file stays blank
    EV per unit           of production and of reserves
    price ÷ value         producers: price ÷ the 12x value; developers and physical holders: price ÷ NAV
    margin over AISC      1 − AISC ÷ spot (producers that report an AISC)
    net debt ÷ earnings   years of owner earnings to repay net debt; below 0 = net cash
    reserve life          as in the valuation (models.reserve_life)
Each group has the median of every measure it has three or more figures for. The table informs only: no signal
changes with it.
"""
from __future__ import annotations

import statistics

from . import models
from .settings import ValidationError, fx

MAIN_METAL = {"gold": "gold", "silver": "silver", "copper": "copper", "uranium": "uranium", "royalty": "gold"}
UNITS = {"gold": "oz", "silver": "oz", "copper": "lb", "uranium": "lb"}
EQUIVALENT = {"gold": "gold-equivalent ounces", "silver": "silver-equivalent ounces", "copper": "copper-equivalent pounds",
              "uranium": "pounds U3O8"}
GROUPS = [   # key, title, kind
    ("gold", "Gold producers", "producer"), ("silver", "Silver producers", "producer"),
    ("copper", "Copper producers", "producer"), ("uranium", "Uranium producers", "producer"),
    ("royalty", "Royalty and streaming companies", "producer"),
    ("developer", "Developers", "nav"), ("physical", "Physical holders", "nav"),
]
MEASURES = ("ev_per_production", "ev_per_reserve", "price_to_value", "aisc_margin", "net_debt_years", "reserve_life")
MIN_FOR_MEDIAN = 3


def group_of(r: dict, c: dict) -> str | None:
    """The peer group a company belongs to, or None (oil, tech, explorers not valued)."""
    if r["model"] in ("developer", "physical"):
        return r["model"]
    if r["model"] != "producer":
        return None
    sector = str(c.get("sector", ""))
    if sector == "royalty":   # metals royalties only: an oil and gas royalty (Freehold) is not compared with them
        return "royalty"
    return sector if sector in MAIN_METAL else None


def _price(metal: str, spot: dict, realised: float | None = None) -> float | None:
    return spot.get(metal) or realised


def equivalent(amounts: dict[str, float], main: str, spot: dict, realised: dict | None = None) -> float | None:
    """{metal: units} as units of `main` at spot (the realised price for a metal with no spot)."""
    to = _price(main, spot)
    if not to:
        return None
    total = 0.0
    for metal, units in amounts.items():
        p = _price(metal, spot, (realised or {}).get(metal))
        if p is None:
            return None
        total += units * p / to
    return total


def production(c: dict, main: str, spot: dict) -> float | None:
    """A year's output in units of `main` (Moz or Mlb), from `metals:`; a reserves block's `yearly_production` when
    there is no metals block (Cameco)."""
    metals = c.get("metals") or []
    if metals:
        per_year = c["period"]["per_year"]
        amounts: dict[str, float] = {}
        for m in metals:
            amounts[m["metal"]] = amounts.get(m["metal"], 0.0) + m["units"] * per_year
        return equivalent(amounts, main, spot, {m["metal"]: m["realised"] for m in metals})
    rv = c.get("reserves") or {}
    if rv.get("yearly_production") and not isinstance(rv.get("units"), dict):
        return equivalent({rv.get("metal") or main: rv["yearly_production"]}, main, spot)
    return None


def reserves(c: dict, main: str, spot: dict, yearly: float | None) -> tuple[float | None, str]:
    """(proven + probable reserves in units of `main`, note). The note says when the figure is derived or missing."""
    rv = c.get("reserves") or {}
    realised = {m["metal"]: m["realised"] for m in c.get("metals") or []}
    if isinstance(rv.get("units"), dict):
        return equivalent(rv["units"], main, spot, realised), ""
    if rv.get("units") is not None:
        metal = rv.get("metal") or next((m["metal"] for m in c.get("metals") or []), main)
        return equivalent({metal: rv["units"]}, main, spot, realised), ""
    if rv.get("life_years") is not None and yearly:
        return rv["life_years"] * yearly, "from the stated reserve life × a year's output"
    return None, "not on file"


def _ratio(a: float | None, b: float | None) -> float | None:
    return a / b if a is not None and b else None


def row(r: dict, c: dict, cfg: dict, group: str) -> dict:
    spot = cfg["spot"]
    main = MAIN_METAL.get(group)
    try:
        to_usd = fx(cfg, r["price_ccy"], "USD")
    except ValidationError:
        to_usd = None
    mcap = r.get("market_value_usd_bn")
    mcap = mcap * 1000 if mcap is not None else None
    shares = c.get("shares_m_balance", c.get("shares_m"))
    net_cash = models.net_cash_ps(c, cfg) * shares * to_usd if shares and to_usd and c.get("balance") is not None else None
    ev = mcap - net_cash if mcap is not None and net_cash is not None else mcap
    out = {"ticker": r["ticker"], "name": r["name"], "model": r["model"], "price": r["price"], "price_ccy": r["price_ccy"],
           "market_cap_usd_m": mcap, "ev_usd_m": ev, "production": None, "reserves": None, "reserves_note": "",
           "ev_per_production": None, "ev_per_reserve": None, "price_to_value": None, "aisc_margin": None,
           "net_debt_years": None, "reserve_life": r.get("reserve_life"), "implied_metal": None,
           "runway_quarters": r.get("runway_quarters"), "signal": r["signal"], "action": r["action"]}
    if r["model"] in ("developer", "physical"):
        out["price_to_value"] = r.get("pnav")
        out["implied_metal"] = r.get("implied_metal_lo") if r["model"] == "physical" else None
        return out
    yearly = production(c, main, spot)
    res, note = reserves(c, main, spot, yearly)
    oe = r.get("oe")
    out.update(production=yearly, reserves=res, reserves_note=note, ev_per_production=_ratio(ev, yearly),
               ev_per_reserve=_ratio(ev, res),
               price_to_value=r["price"] / r["v_low"] if r.get("v_low") and r["v_low"] > 0 else None,
               aisc_margin=1 - r["cost_ratio"] if r.get("cost_ratio") is not None else None,
               net_debt_years=-r["nc"] / oe if oe and oe > 0 and r.get("nc") is not None else None)
    return out


def medians(rows: list[dict]) -> dict:
    out = {}
    for k in MEASURES:
        xs = [x[k] for x in rows if x.get(k) is not None]
        out[k] = statistics.median(xs) if len(xs) >= MIN_FOR_MEDIAN else None
    return out


def _sort_key(x: dict):
    k = x["ev_per_production"] if x["model"] == "producer" else x["price_to_value"]
    return (k is None, k if k is not None else 0.0, x["ticker"])


def table(results: dict, companies: dict, cfg: dict) -> dict | None:
    """The list's peer groups ({groups: [...]}), or None when it has fewer than three miners."""
    by_group: dict[str, list[dict]] = {}
    for t, r in results.items():
        c = companies.get(t)
        g = group_of(r, c) if c else None
        if g:
            by_group.setdefault(g, []).append(row(r, c, cfg, g))
    if sum(len(v) for v in by_group.values()) < MIN_FOR_MEDIAN:
        return None
    groups = []
    for key, title, kind in GROUPS:
        rows = sorted(by_group.get(key, []), key=_sort_key)
        if not rows:
            continue
        main = MAIN_METAL.get(key)
        groups.append({"key": key, "title": title, "kind": kind, "unit": UNITS.get(main, ""),
                       "equivalent": EQUIVALENT.get(main, ""), "rows": rows, "medians": medians(rows)})
    return {"groups": groups,
            "spot": {m: cfg["spot"][m] for m in ("gold", "silver", "copper", "uranium") if m in cfg["spot"]}}

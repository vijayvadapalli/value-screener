"""Ranked CSV, the signal log and the two cross-company scenario grids (as data; the app in web/ draws them).
profit_vs_price.py holds the profit-vs-price method."""
from __future__ import annotations

import csv
import datetime as dt
from pathlib import Path


CSV_COLS = ["group", "rank", "ticker", "name", "model", "sector", "tier", "period", "price", "price_ccy", "price_date", "oe_rep",
            "oe", "nc", "v_low", "v_high", "nav", "coverage_lo", "coverage_hi", "margin_of_safety", "pe", "primary_metal",
            "implied_metal_hi", "implied_growth", "cost_ratio", "zone", "signal", "buy_level", "add_level", "put_level",
            "call_level", "stale", "stale_reason", "flags"]
SIGNAL_LOG_COLS = ["run_date", "ticker", "price", "price_date", "value_low", "value_high", "zone", "put_level", "call_level", "stale"]


def _fmt(x, nd=2):
    if x is None or x == "":
        return ""
    if isinstance(x, float):
        return f"{x:.{nd}f}"
    if isinstance(x, list):
        return "; ".join(str(i) for i in x)
    return str(x)


def write_csv(vals, grow, path: Path):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(CSV_COLS)
        for group, rows in (("metals_energy", vals), ("growth", grow)):
            for r in rows:
                w.writerow([group] + [_fmt(r.get(k), 4) for k in CSV_COLS[1:]])


def append_signals(vals, grow, path: Path, run_at: dt.date):
    new = not path.exists()
    with open(path, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(SIGNAL_LOG_COLS)
        for r in vals + grow:
            w.writerow([run_at.isoformat(), r["ticker"], _fmt(r["price"], 4), r["price_date"], _fmt(r["v_low"], 4),
                        _fmt(r["v_high"], 4), r["zone"], _fmt(r.get("put_level"), 4), _fmt(r.get("call_level"), 4), r["stale"]])


# ------------------------------------------------------------------------------------------------- heatmaps
def _scenario_columns(cfg):
    sp = cfg["spot"]
    metal_cols = [(f"{s*100:+.0f}%" if s else "Spot") + f"\nAu {sp['gold']*(1+s):,.0f} · Ag {sp['silver']*(1+s):.1f}\nU {sp['uranium']*(1+s):.0f}"
                  for s in cfg["metal_scenarios"]]
    growth_cols = [f"{g*100:+.0f}%/yr" if g else "No growth" for g in cfg["growth_scenarios"]]
    return metal_cols, growth_cols


def _label(r):
    return f"{r['rank']}. {r['ticker']}"


def scenario_grids(vals, grow, cfg) -> list[dict]:
    """The two cross-company heatmaps as data for the app: each company's value range in every scenario column and its
    gap to the price (the midpoint ÷ price − 1), which sets its colour. Empty grids are left out."""
    metal_cols, growth_cols = _scenario_columns(cfg)
    grids = []
    for title, rows, cols in (("Metal-price scenarios – value per share", vals, metal_cols),
                              ("Growth scenarios – value per share", grow, growth_cols)):
        if not rows:
            continue
        out_rows = []
        for r in rows:
            cells = [(max(lo, 0), max(hi, 0)) for lo, hi in r["scenarios"]]
            out_rows.append({"ticker": r["ticker"], "label": _label(r), "price": r["price"],
                             "cells": [{"low": lo, "high": hi, "gap": (lo + hi) / 2 / r["price"] - 1 if r["price"] else None}
                                       for lo, hi in cells]})
        grids.append({"title": title, "cols": cols, "rows": out_rows})
    return grids

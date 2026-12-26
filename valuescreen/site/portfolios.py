"""Page data for the model portfolios (model_portfolio.py).

    portfolio_page(result, risk, as_of, notes)  → ModelPortfolioPage
    write_portfolio(...)                        → web/data/model/<profile>.json
"""
from __future__ import annotations

import datetime as dt

from .. import model_portfolio as mp
from . import out, schema

# The report each candidate came from, as an app route; with a company anchor where it has one.
SOURCE_PAGE = {"miners list": "miners", "core list": "core", "oil list": "oil", "tech list": "tech",
               "US screen": "us-screen", "miners screen": "miners-screen"}
LIST_SOURCES = ("miners list", "core list", "oil list", "tech list")


def _source_page(c: dict) -> str | None:
    """'core/FNV' for a holding from one of our lists (every list company has a page), else the report itself."""
    page = SOURCE_PAGE.get(c["source"])
    if page and c.get("anchor") and c["source"] in LIST_SOURCES:
        return f"{page}/{c['anchor']}"
    return page


def holding(c: dict) -> dict:
    st = c.get("stats") or {}
    return {
        "ticker": c["ticker"], "name": c["name"], "yahoo": c.get("yahoo") or c["ticker"], "sleeve": c["sleeve"],
        "sleeve_label": mp.SLEEVE_NAMES[c["sleeve"]], "etf": bool(c.get("etf")), "market_value_bn": c.get("mcap") or None,
        "weight": c["weight"], "target_weight": c["target_weight"], "entry": "full" if c.get("entry") == "full" else "third",
        "why": c.get("why_etf") or " · ".join(x for x in (c.get("value_text"), c.get("quality_text")) if x),
        "momentum": c.get("momentum_text") or "", "volatility": st.get("vol"), "max_fall": st.get("max_fall"),
        "score": c["score"], "buy_level": c.get("buy_level") or None, "exit_rule": c.get("exit_rule") or "",
        "flags": list(c.get("flags") or []), "source": c["source"], "source_page": _source_page(c),
    }


def portfolio_page(result: dict, risk: dict, as_of: dt.date, notes: list[str]) -> dict:
    p, h = mp.PROFILES[result["profile"]], result["holdings"]
    return {
        "schema": out.SCHEMA_VERSION, "kind": "model-portfolio", "profile": result["profile"], "title": p["title"],
        "blurb": p["blurb"], "as_of": as_of, "weights": dict(p["weights"]), "max_weight": p["max_weight"],
        "sleeves": [{"key": k, "label": v["label"], "target": v["target"], "names": v["names"],
                     "now": sum(c["weight"] for c in h if c["sleeve"] == k)} for k, v in result["sleeves"].items()],
        "holdings": [holding(c) for c in h],
        "in_stocks": sum(c["weight"] for c in h if c.get("entry") == "full" and not c.get("etf")), "waiting": result["waiting"],
        "risk": ({"volatility": risk["vol"], "max_fall": risk["max_fall"], "return_1y": risk["return_1y"],
                  "covered": risk["covered"]} if risk else None),
        "next": [{"ticker": c["ticker"], "sleeve_label": mp.SLEEVE_NAMES[c["sleeve"]], "score": c["score"],
                  "why": c.get("value_text") or ""} for c in result["next"]],
        "excluded": dict(sorted(result["excluded"].items(), key=lambda kv: -kv[1])), "notes": list(notes),
    }


def write_portfolio(result: dict, risk: dict, as_of: dt.date, notes: list[str]):
    return out.write(portfolio_page(result, risk, as_of, notes), f"model/{result['profile']}.json", schema.ModelPortfolioPage)

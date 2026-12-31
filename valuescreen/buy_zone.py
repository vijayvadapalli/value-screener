"""Buy-zone and review lists for a portfolio list (list setting `buy_zone: true` – the core list), with a decision log.

A company is in the **buy zone** when all three hold (thresholds under `buy_zone:` in config.yaml):

  valuation   the signal is green – the price is at or below the buy level
  support     the price is at most `near_support` (5%) above the nearest support below it: a level found on the chart
              (chart_levels.levels, marked "auto") or a watched support level shown on the public chart
  RSI         the 14-day RSI is below `max_rsi` (30) – oversold

**Review** = two of the three: worth a look, with the missing one named. Companies with no price history are left out
(no support or RSI to test). Everything comes from the price-chart data the report already builds (price_chart.payload),
so the support, the RSI and the price are the ones the chart shows, in the chart's currency.

The decision log – what you decided and why – lives in data/private/decisions/<list>.yaml, private and never
committed (tools/decide.py adds an entry, for a company in any list). Each entry keeps what the screener said at the
time – price, value, signal – and what would change your mind, so the call can be judged later against what happened.
Only entries marked `public: true` reach the published report; the full log, with each call against today's price and
value, goes to the private build's page (site/private.decisions → web/data-private/decisions/<list>.json).

    rows(results, charts, cfg)            → [{ticker, conditions, met, missing, ...}] for every company with a chart
    split(rows)                           → (buy zone, review)
    load_decisions(list_name)             → entries, newest first
    append_decision(list_name, entry)     → adds one to the log (tools/decide.py)
    review(entries, now)                  → each entry with today's price, value and signal, and how the price moved
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import yaml

from . import loader

FOLDER = loader.ROOT / "data" / "private" / "decisions"
DEFAULTS = {"near_support": 0.05, "max_rsi": 30}
NAMES = {"value": "valuation green", "support": "near support", "rsi": "RSI below {max_rsi:g}"}


def settings(cfg: dict) -> dict:
    return {**DEFAULTS, **(cfg.get("buy_zone") or {})}


def nearest_support(chart: dict) -> tuple[float | None, str]:
    """The nearest support at or below the last price – (price, "auto" | "watched") – or (None, "") when the price is
    below every support found. A watched zone the price sits inside counts as distance 0."""
    last = (chart.get("summary") or {}).get("last")
    if not last:
        return None, ""
    found = [(x["price"], "auto") for x in chart.get("levels") or [] if x["kind"] == "support" and x["price"] <= last]
    found += [(min(x["hi"], last), "watched")   # inside a watched zone: the price itself
              for x in chart.get("watched") or [] if x["kind"] == "support" and x["lo"] <= last]
    return max(found, key=lambda b: b[0]) if found else (None, "")


def evaluate(r: dict, chart: dict, s: dict) -> dict:
    """One company's three checks."""
    summary = chart.get("summary") or {}
    last, rsi = summary.get("last"), summary.get("rsi")
    support, source = nearest_support(chart)
    distance = (last / support - 1) if support else None
    conditions = {"value": r.get("signal") == "green",
                  "support": distance is not None and distance <= s["near_support"],
                  "rsi": rsi is not None and rsi < s["max_rsi"]}
    return {"ticker": r["ticker"], "display_ticker": r.get("display_ticker", r["ticker"]), "name": r.get("name", ""),
            "signal": r.get("signal"), "action": r.get("action", ""), "price": last, "date": summary.get("date"),
            "currency": chart.get("currency") or "", "support": support, "support_source": source, "distance": distance,
            "rsi": rsi, "conditions": conditions, "met": sum(conditions.values()),
            "missing": [NAMES[k].format(**s) for k, ok in conditions.items() if not ok]}


def rows(results: dict, charts: dict, cfg: dict) -> list[dict]:
    """Every company with a price chart, most conditions met first, then the closest to support."""
    s = settings(cfg)
    out = [evaluate(r, charts[t], s) for t, r in results.items() if charts.get(t) and (charts[t].get("summary") or {}).get("last")]
    return sorted(out, key=lambda x: (-x["met"], x["distance"] if x["distance"] is not None else 9, x["ticker"]))


def split(rs: list[dict]) -> tuple[list[dict], list[dict]]:
    return [r for r in rs if r["met"] == 3], [r for r in rs if r["met"] == 2]


# ---------------------------------------------------------------------------------------------- the decision log
def decisions_file(list_name: str) -> Path:
    return FOLDER / f"{list_name}.yaml"


def load_decisions(list_name: str, folder: Path | None = None) -> list[dict]:
    """The log's entries, newest first: {date, ticker, decision, note, revisit, price, currency, value, value_low,
    signal, action, public} – the figures are what the screener said when the entry was made (None in older entries).
    Missing file → []."""
    f = (folder or FOLDER) / f"{list_name}.yaml"
    if not f.exists():
        return []
    raw = yaml.safe_load(f.read_text(encoding="utf-8")) or []
    out = []
    for x in raw if isinstance(raw, list) else raw.get("decisions") or []:
        if not isinstance(x, dict) or not x.get("ticker"):
            continue
        d = x.get("date")
        d = d if isinstance(d, dt.date) else dt.date.fromisoformat(str(d))
        out.append({"date": d, "ticker": str(x["ticker"]).upper(), "decision": str(x.get("decision") or ""),
                    "note": str(x.get("note") or ""), "revisit": str(x.get("revisit") or ""), "price": x.get("price"),
                    "currency": str(x.get("currency") or ""), "value": str(x.get("value") or ""),
                    "value_low": x.get("value_low"), "signal": x.get("signal") or None, "action": str(x.get("action") or ""),
                    "public": x.get("public") is True})
    return sorted(out, key=lambda x: x["date"], reverse=True)


HEADER = ("# Decision log for the {name} list – what you decided and why. PRIVATE: data/private/ is never committed.\n"
          "# Add an entry with tools/decide.py, or by hand. `public: true` shows that entry in the published report.\n")


def append_decision(list_name: str, entry: dict, folder: Path | None = None) -> Path:
    """Adds one entry at the end of the log (the file and its folder are created when missing; comments are kept)."""
    f = (folder or FOLDER) / f"{list_name}.yaml"
    f.parent.mkdir(parents=True, exist_ok=True)
    text = f.read_text(encoding="utf-8") if f.exists() else HEADER.format(name=list_name)
    if text and not text.endswith("\n"):
        text += "\n"
    item = {k: v for k, v in entry.items() if v is not None}
    f.write_text(text + yaml.safe_dump([item], sort_keys=False, allow_unicode=True, width=120), encoding="utf-8")
    return f


# which way the price should go for the call to look right: a buy wants it up, a sell or a pass wants it down
WANTS_UP = {"buy", "add", "hold"}
WANTS_DOWN = {"sell", "trim", "skip", "wait"}


def review(entries: list[dict], now: dict[str, dict]) -> list[dict]:
    """Each entry with today's figures from `now` (ticker → {price, price_ccy, value, value_low, signal, action}, the
    list page's rows): how far the price has moved since, and whether that is the way the call wanted ("right",
    "wrong", or "" for a move under 2%, a review or rule, a different currency or a missing price)."""
    out = []
    for e in entries:
        n = now.get(e["ticker"]) or {}
        change = None
        if e.get("price") and n.get("price") and (not e.get("currency") or e["currency"] == n.get("price_ccy")):
            change = n["price"] / e["price"] - 1
        verdict = ""
        if change is not None and abs(change) >= 0.02:
            if e["decision"] in WANTS_UP:
                verdict = "right" if change > 0 else "wrong"
            elif e["decision"] in WANTS_DOWN:
                verdict = "right" if change < 0 else "wrong"
        out.append({**e, "now_price": n.get("price"), "now_currency": n.get("price_ccy") or "", "now_value": n.get("value") or "",
                    "now_value_low": n.get("value_low"), "now_signal": n.get("signal"), "now_action": n.get("action") or "",
                    "change": change, "verdict": verdict})
    return out

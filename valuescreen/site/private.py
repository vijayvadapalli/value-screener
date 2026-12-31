"""The private pages' data, written to web/data-private/ and shown only by the local, private build of the app
(tools/private_site.sh). Never published: the site that goes to Cloudflare is built from web/data/ alone.

    decisions(list_name, title, rows, entries, cfg, results)     → decisions/<list>.json: the whole log against today's
                                                                   figures, and the buy zone where the list has one
    research(week, rows, changed, charts, links, weeks)          → research/<date>.json, and research/<date>/<asset>.chart.json
"""
from __future__ import annotations

import re
from pathlib import Path

from .. import buy_zone as bz
from .. import kinds
from .. import research as R
from . import out, schema
from .lists import buy_zone
from .screens import chart_page


# ------------------------------------------------------------------------------------------------- decisions
def now_figures(results: dict[str, dict]) -> dict[str, dict]:
    """Today's price, value and signal per company, as the list page shows them – what each decision is held against."""
    return {t: {"price": r["price"], "price_ccy": r["price_ccy"], "value": out.rich(kinds.of(r["model"]).value_cell(r)[0]),
                "value_low": r.get("v_low"), "signal": r["signal"], "action": r["action"]} for t, r in results.items()}


def decisions(list_name: str, title: str, rows: list[dict] | None, entries: list[dict], cfg: dict,
              results: dict[str, dict] | None = None, root: Path | None = None) -> Path:
    """Every decision in a list's log, not only the ones marked public, each against today's figures; with the buy
    zone and review lists where the list has them (`rows`, None otherwise)."""
    keep = ("date", "ticker", "decision", "note", "revisit", "price", "currency", "value", "value_low", "signal", "action",
            "now_price", "now_currency", "now_value", "now_value_low", "now_signal", "now_action", "change", "verdict")
    log = [{k: e[k] for k in keep} for e in bz.review(entries, now_figures(results or {}))]
    page = {"schema": out.SCHEMA_VERSION, "kind": "decisions", "list": list_name, "title": title, "as_of": cfg["as_of"],
            "file": f"data/private/decisions/{list_name}.yaml", "log": log,
            "buy_zone": buy_zone(rows, entries, cfg, private=True) if rows is not None else None}
    return out.write(page, f"decisions/{list_name}.json", schema.DecisionsPage, private=True, root=root)


# ------------------------------------------------------------------------------------------------- research
ORDER = {"triggered": 0, "near": 1, "waiting": 2, "no price": 3}


def _level(x: dict) -> dict:
    return {"lo": x["lo"], "hi": x["hi"], "tf": x.get("tf") or ""}


def _levels(item: dict, kind: str) -> list[dict]:
    """The item's levels of one kind, daily first, then weekly and monthly."""
    return [_level(x) for tf in ("D", "W", "M") for x in R.levels(item, (kind,), tfs=(tf,))]


def _rule(rule: dict, asset: str, price: float | None) -> dict:
    lo, hi = R._band(rule["level"])
    return {"asset": asset, "when": str(rule["when"]), "lo": lo, "hi": hi, "then": str(rule["then"]), "price": price,
            "gap": rule["gap"], "status": rule["status"]}


def _ours(o: dict, link: str | None) -> dict | None:
    """Our valuation in one line: the action, margin of safety or the growth the price needs, and our levels."""
    if not o.get("signal"):
        return None
    bits = []
    if o.get("mos") is not None and o.get("model") != "growth":
        bits.append(f"margin of safety {o['mos'] * 100:+.0f}%")
    if o.get("growth") is not None:
        bits.append(f"price needs {o['growth'] * 100:+.1f}%/yr growth")
    for name, label in (("buy", "buy"), ("add", "add"), ("value_lo", "12x value"), ("sell", "sell")):
        if o.get(name):
            bits.append(f"{label} {o[name]:,.2f}")
    return {"signal": o["signal"], "action": o.get("action") or "", "summary": " · ".join(bits), "link": link}


def _file_name(key: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]", "_", key)


def research(week: dict, rows: list[dict], changed: dict, charts: dict, links: dict, weeks: list[dict],
             root: Path | None = None) -> list[Path]:
    """One capture's page and its charts. `rows` from research.evaluate, `changed` from research.changes, `charts`
    {asset: price_chart payload}, `links` {asset: its page in the site}, `weeks` every capture (for the history)."""
    date = week["date"].isoformat()
    folder = f"research/{date}"
    out.replace_folder(folder, private=True, root=root)
    written = []
    assets = []
    for row in rows:
        key, item = row["key"], row["item"]
        chart_path = None
        if charts.get(key):
            chart_path = f"{folder}/{_file_name(key)}.chart.json"
            written.append(out.write(chart_page(charts[key]), chart_path, schema.PriceChart, private=True, root=root))
        history = ([{"date": w["date"], "support": _levels(w["assets"][key], "support"),
                     "resistance": _levels(w["assets"][key], "resistance"), "stance": str(w["assets"][key].get("stance") or "")}
                    for w in weeks if w["assets"].get(key)] if len(weeks) > 1 else [])
        assets.append({
            "key": key, "name": str(item.get("name") or ""), "kind": str(item.get("kind") or ""),
            "symbol": item.get("symbol") or None, "price": row["price"], "stance": str(item.get("stance") or ""),
            "support": _levels(item, "support"), "resistance": _levels(item, "resistance"),
            "targets": [dict(zip(("lo", "hi"), R._band(t)), tf="") for t in item.get("targets") or []],
            "nearest_support": _level(row["support"]) if row["support"] else None, "support_gap": row["support_gap"],
            "nearest_resistance": _level(row["resistance"]) if row["resistance"] else None,
            "resistance_gap": row["resistance_gap"],
            "rules": [_rule(r, key, row["price"]) for r in row["rules"]],
            "notes": [str(n) for n in item.get("notes") or []],
            "ours": _ours(row["ours"], links.get(key)), "compare": row["compare"], "changes": changed.get(key, []),
            "history": history, "chart": chart_path,
        })
    rules = sorted((r for a in assets for r in a["rules"]),
                   key=lambda r: (ORDER[r["status"]], abs(r["gap"]) if r["gap"] is not None else 9))
    compares = [c for a in assets for c in a["compare"]]
    page = {
        "schema": out.SCHEMA_VERSION, "kind": "research", "date": date, "title": str(week.get("title") or ""),
        "weeks": [w["date"].isoformat() for w in weeks], "near": R.NEAR,
        "counts": {"triggered": sum(r["status"] == "triggered" for r in rules), "near": sum(r["status"] == "near" for r in rules),
                   "agree": sum(c.startswith("agree") for c in compares),
                   "conflict": sum(c.startswith("conflict") for c in compares)},
        "rules": rules, "assets": assets,
        "themes": [str(t) for t in week.get("themes") or []],
        "macro": [{"name": str(k), "text": str(v)} for k, v in (week.get("macro") or {}).items()],
    }
    written.append(out.write(page, f"research/{date}.json", schema.ResearchPage, private=True, root=root))
    return written

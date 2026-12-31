"""What changed: the top of the home page (web/data/changes.json), written after every list run.

Three short lists, across every list on the site:
  events     the last WINDOW_DAYS days: signal changes (each list's runs.json, every company against its own previous
             run) and buy- or sell-zone alerts (output/alerts.log) – one event when both happen on a day – newest first
  near_buy   today: green, cheap but held at blue, or within NEAR_BUY of the buy level, by list (core first)
  results    results out but not yet read into the company file, and results due in the next DUE_DAYS days

Everything here comes from figures the site already shows: no private data. A company in two lists appears once,
linked to the first list that has it (core first).
"""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

import yaml

from .. import loader
from . import out

WINDOW_DAYS = 7
NEAR_BUY = 0.05          # within 5% above the buy level counts as near
DUE_DAYS = 14
FIRST = ("core", "watchlist")   # these lists come first; the rest alphabetically
ALERTS = out.ROOT / "output" / "alerts.log"
_ALERT = re.compile(r"^(\d{4}-\d{2}-\d{2}) (.+?): (\S+): (.*)$")
_RANK = {"green": 0, "held": 1, "near": 2}


def _list_pages(root: Path) -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted((root / "lists").glob("*.json"))]


def _in_order(pages: list[dict]) -> list[dict]:
    return sorted(pages, key=lambda p: (FIRST.index(p["list"]) if p["list"] in FIRST else len(FIRST), p["list"]))


def _link(page: dict, ticker: str) -> str:
    return f"/{page['list']}/{ticker}" if page["company_pages"] else f"/{page['list']}"


def _runs(path: Path) -> dict:
    try:
        return json.loads(path.read_text()) if path.exists() else {}
    except (OSError, ValueError):
        return {}


def signal_events(runs: dict, tickers, since: dt.date) -> list[dict]:
    """Each company's signal against its own previous run, for the runs on or after `since`."""
    events = []
    for t in tickers:
        seen = [(d, runs[d][t]) for d in sorted(runs) if t in runs[d]]
        for (_, before), (day, now) in zip(seen, seen[1:]):
            if day >= since.isoformat() and before.get("signal") and now.get("signal") and before["signal"] != now["signal"]:
                events.append({"date": day, "ticker": t, "before": before["signal"], "after": now["signal"],
                               "price": now.get("price")})
    return events


def alert_events(lines, since: dt.date) -> list[dict]:
    """The alerts log's lines on or after `since`: {date, list title, ticker, text}."""
    found = []
    for line in lines:
        m = _ALERT.match(line.strip())
        if m and m[1] >= since.isoformat():
            found.append({"date": m[1], "list_title": m[2], "ticker": m[3], "text": m[4]})
    return found


def alert_tone(text: str) -> str:
    if text.startswith("buy"):
        return "green"
    if text.startswith("sell"):
        return "red"
    return "blue" if text.startswith("cheap") else ""


def near_buy(row: dict) -> str | None:
    """green | held (at or below the buy level, held at blue) | near (within NEAR_BUY above it) | None."""
    if row["signal"] == "green":
        return "green"
    buy = row.get("buy_level")
    if not buy or row["signal"] == "red":
        return None
    if row["price"] <= buy:
        return "held"
    return "near" if row["price"] <= buy * (1 + NEAR_BUY) else None


def _next_reports() -> dict:
    """{TICKER: (next_report, period label)} from every company file."""
    found = {}
    for folder in loader.company_folders().values():
        for f in sorted(folder.glob("*.yaml")):
            c = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
            period = c.get("period") or {}
            nxt = period.get("next_report")
            if c.get("ticker") and isinstance(nxt, dt.date):
                found.setdefault(str(c["ticker"]).upper(), (nxt, str(period.get("label") or "")))
    return found


def build(today: dt.date, pages: list[dict], runs_for, alert_lines, next_reports: dict) -> dict:
    """The page, from the list pages, each list's runs (runs_for(list name) → runs.json content), the alerts log's
    lines and {TICKER: (next_report, label)}. Pure: no files."""
    since = today - dt.timedelta(days=WINDOW_DAYS)
    pages = _in_order(pages)
    home, rows = {}, {}                      # ticker → its first list page, its row there
    for page in pages:
        for r in page["companies"]:
            home.setdefault(r["ticker"], page)
            rows.setdefault(r["ticker"], r)
    titles = {page["title"]: page for page in pages}

    def company(t: str, page: dict | None = None) -> dict:
        page = page or home[t]
        r = rows[t]
        return {"ticker": t, "display_ticker": r["display_ticker"], "name": r["name"], "link": _link(page, t)}

    # a zone alert and the signal change behind it, on the same day, are one event
    alerts = {}
    for a in alert_events(alert_lines, since):
        if a["ticker"] in home:
            alerts.setdefault((a["date"], a["ticker"]), a)
    events = {}
    for page in pages:
        for e in signal_events(runs_for(page["list"]), [r["ticker"] for r in page["companies"]], since):
            a = alerts.pop((e["date"], e["ticker"]), None)
            events.setdefault((e["date"], e["ticker"]), {
                "date": e["date"], **company(e["ticker"]), "kind": "signal", "before": e["before"], "after": e["after"],
                "text": a["text"] if a else "", "tone": e["after"] if e["after"] != "grey" else ""})
    for (day, t), a in alerts.items():
        events[(day, t)] = {"date": day, **company(t, titles.get(a["list_title"])), "kind": "zone", "before": None,
                            "after": None, "text": a["text"], "tone": alert_tone(a["text"])}
    events = sorted(events.values(), key=lambda e: (e["date"], e["display_ticker"]), reverse=True)

    near = []
    for t, r in rows.items():
        status = near_buy(r)
        if status:
            buy = r.get("buy_level")
            near.append({**company(t), "list_title": home[t]["title"], "status": status, "price": r["price"], "price_ccy": r["price_ccy"],
                         "buy_level": buy, "gap": r["price"] / buy - 1 if buy else None, "signal": r["signal"],
                         "action": r["action"], "caps": r["signal_caps"]})
    order = [page["title"] for page in pages]
    near.sort(key=lambda n: (order.index(n["list_title"]), _RANK[n["status"]], n["gap"] if n["gap"] is not None else 0))

    results = []
    for t in rows:
        if t.upper() not in next_reports:
            continue
        nxt, label = next_reports[t.upper()]
        if nxt < today or (nxt - today).days <= DUE_DAYS:
            results.append({**company(t), "date": nxt, "overdue": nxt < today, "label": label})
    results.sort(key=lambda x: (not x["overdue"], x["date"]))

    return {"schema": out.SCHEMA_VERSION, "kind": "changes", "as_of": today, "since": since,
            "window_days": WINDOW_DAYS, "events": events, "near_buy": near, "results": results}


def write(today: dt.date, root: Path | None = None) -> Path:
    """Rebuilds web/data/changes.json from the list pages already written, the runs and the alerts log."""
    from .schema import ChangesPage
    root = root or out.PUBLIC
    pages = _list_pages(root)

    def runs_for(name: str) -> dict:
        try:
            folder = loader.list_folder(name)
        except OSError:
            folder = None
        return _runs(loader.output_folder(folder) / "runs.json")

    alert_lines = ALERTS.read_text(encoding="utf-8").splitlines() if ALERTS.exists() else []
    return out.write(build(today, pages, runs_for, alert_lines, _next_reports()), "changes.json", ChangesPage, root=root)

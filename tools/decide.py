"""Adds an entry to a list's PRIVATE decision log, data/private/decisions/<list>.yaml (git-ignored).

    python tools/decide.py AEM wait "RSI 34, not oversold yet; support 152 holds" --revisit "a close under 150"
    python tools/decide.py FNV buy "first third at support" --price 181.40 --public
    python tools/decide.py AG rule "Mexican silver mines replace reserves as they mine: 5 years is enough" --list miners

The company can be in any list; without --list the first list that has it is used (core, then watchlist, miners, tech,
oil, nifty50, midcap150). The entry keeps what the screener says today – price, value, signal, from the list's last run
(web/data/lists/<list>.json) – so the call can be judged later against what happened; --price records the price you
actually acted at instead of the last close. --revisit says what would change your mind.

The private page /private/decisions/<list> shows the whole log, each call against today's figures, after the next run
(tools/private_site.sh, on this Mac only). Only entries added with --public appear in the published report (lists with a
buy zone: core). Edit the YAML by hand to change or remove an entry.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from valuescreen import buy_zone, loader  # noqa: E402

DECISIONS = ("buy", "add", "hold", "wait", "skip", "trim", "sell", "review", "rule")
LISTS = ("core", "watchlist", "miners", "tech", "oil", "nifty50", "midcap150")
PAGES = ROOT / "web" / "data" / "lists"


def find_list(ticker: str) -> str | None:
    """The first list that has the company."""
    return next((name for name in LISTS if ticker in {t.upper() for t in loader.load_list(name)}), None)


def snapshot(list_name: str, ticker: str, pages: Path | None = None) -> dict:
    """What the list's last run says about the company: price, currency, value (as the list shows it), signal, action.
    {} when the list has not been run or the company is not on its page."""
    path = (pages or PAGES) / f"{list_name}.json"
    if not path.exists():
        return {}
    row = next((c for c in json.loads(path.read_text(encoding="utf-8"))["companies"] if c["ticker"] == ticker), None)
    if not row:
        return {}
    return {"price": row["price"], "currency": row["price_ccy"], "value": row["value"], "value_low": row.get("value_low"),
            "signal": row["signal"], "action": row["action"]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Add an entry to a list's private decision log.")
    ap.add_argument("ticker")
    ap.add_argument("decision", help="one of: " + ", ".join(DECISIONS))
    ap.add_argument("note", nargs="?", default="", help="why – one line")
    ap.add_argument("--revisit", help="what would change your mind – one line")
    ap.add_argument("--list", help="the list (default: the first that has the company)")
    ap.add_argument("--price", type=float, help="the price you acted at (default: the last close)")
    ap.add_argument("--date", help="YYYY-MM-DD (default today)")
    ap.add_argument("--public", action="store_true", help="show this entry in the published report")
    a = ap.parse_args(argv)
    ticker, decision = a.ticker.upper(), a.decision.lower()
    if decision not in DECISIONS:
        ap.error(f"decision must be one of: {', '.join(DECISIONS)}")
    list_name = a.list or find_list(ticker)
    if not list_name:
        ap.error(f"{ticker} is in none of the lists ({', '.join(LISTS)})")
    if ticker not in {t.upper() for t in loader.load_list(list_name)}:
        ap.error(f"{ticker} is not in the {list_name} list")
    date = dt.date.fromisoformat(a.date) if a.date else dt.date.today()
    then = snapshot(list_name, ticker)
    if not then:
        print(f"note: no figures for {ticker} – run the {list_name} report first to record its price, value and signal")
    entry = {"date": date, "ticker": ticker, "decision": decision, "note": a.note or None, "revisit": a.revisit or None,
             **then, "public": True if a.public else None}
    if a.price is not None:
        entry["price"] = a.price
    path = buy_zone.append_decision(list_name, entry)
    shown = f" at {entry['price']} {entry.get('currency', '')}".rstrip() if entry.get("price") else ""
    where = path.relative_to(ROOT) if ROOT in path.parents else path
    print(f"added to {where}: {date} {ticker} {decision}{shown}" + (" (public)" if a.public else " (private)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Price alerts: a Mac notification when a company moves into or out of its buy or sell zone.

`python -m valuescreen run --list core --alerts` (the daily job, through tools/update.sh) puts each company in one of:

  add     green, at or below the add level (tier A: 12x)
  start   green, at or below the buy level
  held    in the buy band but held at blue (a cyclical, weak cash conversion, a short cash runway, stale results)
  sell    at or above the sell level (25x, or 1.5 × NAV …)
  –       anything else

and compares it with the zone recorded at the last alert run (output/alerts.json, shared by every list, so a company
in two lists alerts once). Each change is a notification and a line in output/alerts.log. The first run for a company
only records it. A run without --alerts neither alerts nor records, so a run by hand never uses up an alert.
"""
from __future__ import annotations

import datetime as dt
import json
import shutil
import subprocess
import sys
from pathlib import Path

from .fmt import money

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "output" / "alerts.json"
LOG = ROOT / "output" / "alerts.log"
TITLE = "Value Screener"
MOST = 4          # more changes than this go in one notification


def zone_of(r: dict) -> str:
    if r.get("band") == "SELL":
        return "sell"
    if r.get("band") != "BUY":
        return "–"
    if r.get("signal") != "green":
        return "held"
    return "add" if r.get("buy_step") == "add" else "start"


def message(r: dict, before: str, now: str) -> str:
    """One line: the ticker, what changed, the price against the level that matters."""
    ccy, price = r["price_ccy"], r["price"]
    at = money(price, ccy)
    if now == "add":
        return f"{r['ticker']}: buy – add, {at} at or below the add level {money(r.get('add_level'), ccy)}"
    if now == "start":
        return f"{r['ticker']}: buy – start, {at} at or below the buy level {money(r.get('buy_level'), ccy)}"
    if now == "held":
        why = ", ".join(r.get("signal_caps") or []) or ("stale results" if r.get("stale") else "capped")
        return f"{r['ticker']}: cheap at {at} but held at blue ({why})"
    if now == "sell":
        return f"{r['ticker']}: sell zone, {at} at or above {money(r.get('call_level'), ccy)}"
    if before == "sell":
        return f"{r['ticker']}: left the sell zone, {at}"
    return f"{r['ticker']}: left the buy zone, {at} (buy level {money(r.get('buy_level'), ccy)})"


def changes(results: dict, state: dict) -> tuple[list[str], dict]:
    """(the alert lines, the new state). Pure: no files, no notifications."""
    lines, new = [], dict(state)
    for t, r in sorted(results.items()):
        now = zone_of(r)
        before = state.get(t)
        new[t] = now
        if before is not None and before != now:
            lines.append(message(r, before, now))
    return lines, new


def check(results: dict, list_name: str, today: dt.date, notify=None, state_file: Path = STATE, log_file: Path = LOG) -> list[str]:
    """Compares, records, logs and notifies. Returns lines for the run log."""
    state = json.loads(state_file.read_text()) if state_file.exists() else {}
    lines, new = changes(results, state)
    state_file.parent.mkdir(parents=True, exist_ok=True)
    state_file.write_text(json.dumps(new, indent=1, sort_keys=True), encoding="utf-8")
    if not lines:
        return [f"alerts: no zone changes in {list_name}"]
    with log_file.open("a", encoding="utf-8") as f:
        f.writelines(f"{today} {list_name}: {x}\n" for x in lines)
    send = notify or notify_mac
    if len(lines) > MOST:
        send(f"{len(lines)} zone changes in {list_name}", "; ".join(lines))
    else:
        for x in lines:
            send(list_name, x)
    return [f"alert: {x}" for x in lines]


def notify_mac(subtitle: str, text: str) -> None:
    """A notification on this Mac (osascript); nothing elsewhere. The text goes as an argument, never into the script."""
    if sys.platform != "darwin" or not shutil.which("osascript"):
        return
    script = ["-e", "on run argv", "-e", "display notification (item 3 of argv) with title (item 1 of argv) subtitle (item 2 of argv)",
              "-e", "end run"]
    subprocess.run(["osascript", *script, TITLE, subtitle, text], check=False, capture_output=True, timeout=30)

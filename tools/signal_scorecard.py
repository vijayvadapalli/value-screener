"""The signal scorecard: did the buy and sell zones work? From the signal logs every run appends (output/signals_log.csv
and the miners, Nifty 50 and Midcap 150 ones – never the private portfolio's).

    python tools/signal_scorecard.py        # → output/signal-scorecard.md (the weekly brief includes it)

A signal is a company entering a zone: the first run at BUY (start, add or cyclical) or SELL after a run in another
zone, or its first logged run. Its return runs from the price at that run to the company's latest logged price, and is
set against every company logged in both runs (the same window, equal weight) – so a rising market does not make every
buy look right. "Right" = a buy that beat that average, a sell that lagged it. Stale and unvalued rows are left out.
A few weeks of history says little: the card says how long it covers. Signals under a week old wait.
"""
from __future__ import annotations

import csv
import datetime as dt
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOGS = [ROOT / "output" / "signals_log.csv", *(ROOT / "output" / f / "signals_log.csv" for f in ("miners", "nifty50", "midcap150"))]
OUT = ROOT / "output" / "signal-scorecard.md"
MEANINGFUL_DAYS = 90   # below this the card says it is a first look
MIN_DAYS = 7           # a signal younger than this is not scored yet


def zone_group(zone: str) -> str | None:
    """buy / sell / hold, or None for a row that is stale or not valued."""
    if "stale" in zone.lower() or zone.startswith(("NOT VALUED", "STALE")):
        return None
    if zone.startswith("BUY"):
        return "buy"
    if zone.startswith("SELL"):
        return "sell"
    return "hold"


def read(paths) -> dict[str, dict[str, tuple[float, str]]]:
    """{run date: {log/ticker: (price, zone group)}} – the last row wins when a day has two runs."""
    runs: dict[str, dict] = {}
    for path in paths:
        if not path.exists():
            continue
        with path.open(newline="") as f:
            for row in csv.DictReader(f):
                try:
                    price = float(row["price"])
                except (TypeError, ValueError):
                    continue
                if price > 0:
                    runs.setdefault(row["run_date"], {})[f"{path.parent.name}/{row['ticker']}"] = (price, zone_group(row["zone"]))
    return dict(sorted(runs.items()))


def signals(runs: dict) -> list[dict]:
    """Each entry into the buy or sell zone, with its return to the latest run and the average return of every company
    logged in both runs."""
    dates = list(runs)
    if not dates:
        return []
    last = runs[dates[-1]]
    out, before = [], {}
    for d in dates:
        for key, (price, group) in runs[d].items():
            prev = before.get(key)
            young = (dt.date.fromisoformat(dates[-1]) - dt.date.fromisoformat(d)).days < MIN_DAYS
            if group in ("buy", "sell") and prev != group and key in last and not young:
                both = [last[k][0] / p - 1 for k, (p, _) in runs[d].items() if k in last]
                out.append(dict(date=d, key=key, ticker=key.split("/", 1)[1], group=group, price=price,
                                ret=last[key][0] / price - 1, market=statistics.mean(both) if both else 0.0))
            if group is not None:
                before[key] = group
    return out


def card(runs: dict, today: dt.date) -> str:
    dates = list(runs)
    if len(dates) < 2:
        return "## Signal scorecard\n- not enough runs logged yet"
    first, last = dt.date.fromisoformat(dates[0]), dt.date.fromisoformat(dates[-1])
    span = (last - first).days
    sig = signals(runs)
    lines = [f"## Signal scorecard ({first:%d %b %Y} – {last:%d %b %Y}, {len(dates)} run days)"]
    if span < MEANINGFUL_DAYS:
        lines.append(f"_{span} days of history – a first look, not evidence; it means more from about "
                     f"{first + dt.timedelta(days=MEANINGFUL_DAYS):%B %Y}._")
    lines.append(f"Signals younger than {MIN_DAYS} days are not scored yet.")
    lines += ["", "| Zone entered | Signals | Average return since | All companies, same windows | Right |", "|---|---|---|---|---|"]
    for group, right in (("buy", lambda s: s["ret"] > s["market"]), ("sell", lambda s: s["ret"] < s["market"])):
        g = [s for s in sig if s["group"] == group]
        if not g:
            lines.append(f"| {group} | 0 | – | – | – |")
            continue
        avg, mkt = statistics.mean(s["ret"] for s in g), statistics.mean(s["market"] for s in g)
        lines.append(f"| {group} | {len(g)} | {avg:+.1%} | {mkt:+.1%} | {sum(right(s) for s in g)}/{len(g)} |")
    recent = sorted(sig, key=lambda s: s["date"], reverse=True)[:8]
    if recent:
        lines += ["", "Latest:"] + [f"- {s['date']} **{s['ticker']}** entered {s['group']} at {s['price']:,.2f}: "
                                     f"{s['ret']:+.1%} since (all companies {s['market']:+.1%})" for s in recent]
    return "\n".join(lines)


def main() -> int:
    text = card(read(LOGS), dt.date.today())
    OUT.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())

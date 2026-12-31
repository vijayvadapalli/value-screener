"""Delete old dated report copies in output/, keeping the newest few of each kind, and trim the job logs.

    python tools/prune_reports.py              # keep the newest 15 of each report, and 30 runs in each log
    python tools/prune_reports.py --keep 10 --log-runs 20
    python tools/prune_reports.py --dry-run    # list what would go

Only dated HTML copies are touched – files named <Name>_<DDMonYYYY>.html, such as Core_Value_vs_Price_23Dec2026.html,
US_Screen_…, Model_balanced_… – grouped by folder and name. Databases, price history, caches, backups, logs, the
private folder and the latest reports in reports/ are never touched. Nothing reads the old copies: run-to-run changes
come from runs.json and signals_log.csv.

The job logs (output/logs/*.log) keep their last 30 runs; a run starts at a "=== <time> <job>" line. They are only
for finding out why a run failed – the records worth keeping (signals, alerts, prices, decisions) live elsewhere. A
log is cut in place, not replaced, because the running job is still writing to it.
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "output"
DATED = re.compile(r"^(?P<name>.+)_(?P<date>\d{2}[A-Z][a-z]{2}\d{4})\.html$")
SKIP = {"private", "backups", "logs"}
LOGS = OUTPUT / "logs"


def dated_reports(root: Path = OUTPUT):
    groups = defaultdict(list)
    for f in root.rglob("*.html"):
        if SKIP & set(f.relative_to(root).parts[:-1]):
            continue
        m = DATED.match(f.name)
        if not m:
            continue
        try:
            day = dt.datetime.strptime(m["date"], "%d%b%Y").date()
        except ValueError:
            continue
        groups[(f.parent, m["name"])].append((day, f))
    return groups


def prune(keep: int, dry_run: bool = False, root: Path = OUTPUT):
    gone = []
    for _, files in sorted(dated_reports(root).items()):
        files.sort(reverse=True)
        for _, f in files[keep:]:
            gone.append(f)
            if not dry_run:
                f.unlink()
    return gone


def run_starts(lines):
    """Where each run begins: a "=== " line that is not a run's "finished" line."""
    return [i for i, line in enumerate(lines) if line.startswith("=== ") and "finished" not in line]


def trim_log(path: Path, runs: int, dry_run: bool = False) -> int:
    """Keep the last `runs` runs of a job log; returns how many lines were (or would be) cut."""
    with open(path, "r+", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
        starts = run_starts(lines)
        if len(starts) <= runs:
            return 0
        cut = starts[-runs]
        if not dry_run:
            f.seek(0)
            f.writelines(lines[cut:])
            f.truncate()
        return cut


def trim_logs(runs: int, dry_run: bool = False, logs: Path = LOGS):
    return {p: n for p in sorted(logs.glob("*.log")) if (n := trim_log(p, runs, dry_run))}


def main():
    ap = argparse.ArgumentParser(description="Delete old dated report copies in output/")
    ap.add_argument("--keep", type=int, default=15, help="how many of each report to keep (default 15)")
    ap.add_argument("--log-runs", type=int, default=30, help="how many runs to keep in each job log (default 30)")
    ap.add_argument("--dry-run", action="store_true", help="only list what would be deleted")
    args = ap.parse_args()
    if args.keep < 1 or args.log_runs < 1:
        ap.error("--keep and --log-runs must be at least 1")
    gone = prune(args.keep, args.dry_run)
    size = sum(f.stat().st_size for f in gone) if args.dry_run else None
    for f in gone:
        print(("would delete " if args.dry_run else "deleted ") + str(f.relative_to(ROOT)))
    extra = f" ({size / 1e6:.0f} MB)" if size is not None else ""
    print(f"{len(gone)} old report(s){' to delete' if args.dry_run else ' deleted'}{extra}, newest {args.keep} of each kept")
    for p, n in trim_logs(args.log_runs, args.dry_run).items():
        print(f"{p.name}: {n} old line(s){' to cut' if args.dry_run else ' cut'}, last {args.log_runs} runs kept")


if __name__ == "__main__":
    main()

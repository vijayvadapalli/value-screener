"""Delete old dated report copies in output/, keeping the newest few of each kind.

    python tools/prune_reports.py              # keep the newest 15 of each report
    python tools/prune_reports.py --keep 10
    python tools/prune_reports.py --dry-run    # list what would go

Only dated HTML copies are touched – files named <Name>_<DDMonYYYY>.html, such as Core_Value_vs_Price_23Dec2026.html,
US_Screen_…, Model_balanced_… – grouped by folder and name. Databases, price history, caches, backups, logs, the
private folder and the latest reports in reports/ are never touched. Nothing reads the old copies: run-to-run changes
come from runs.json and signals_log.csv.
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


def main():
    ap = argparse.ArgumentParser(description="Delete old dated report copies in output/")
    ap.add_argument("--keep", type=int, default=15, help="how many of each report to keep (default 15)")
    ap.add_argument("--dry-run", action="store_true", help="only list what would be deleted")
    args = ap.parse_args()
    if args.keep < 1:
        ap.error("--keep must be at least 1")
    gone = prune(args.keep, args.dry_run)
    size = sum(f.stat().st_size for f in gone) if args.dry_run else None
    for f in gone:
        print(("would delete " if args.dry_run else "deleted ") + str(f.relative_to(ROOT)))
    extra = f" ({size / 1e6:.0f} MB)" if size is not None else ""
    print(f"{len(gone)} old report(s){' to delete' if args.dry_run else ' deleted'}{extra}, newest {args.keep} of each kept")


if __name__ == "__main__":
    main()

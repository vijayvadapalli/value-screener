#!/bin/sh
# The scheduled jobs. launchd runs them (~/Library/LaunchAgents/com.valuescreener.daily.plist and .weekly.plist), and
# you can run them by hand the same way:
#   tools/scheduled.sh daily               Mon–Fri 22:30   prices, price history and the core and watchlist reports,
#                                                          then the site is published if they all succeeded
#   tools/scheduled.sh weekly [options]    Sat 08:00       tools/weekly.py (options go to it), which publishes the
#                                                          site as its last step
# Each then deletes the old dated files in output/ (tools/prune_reports.py). The jobs run one at a time
# (tools/one_at_a_time.sh): one that finds the other running waits for it to finish.
set -u
cd "$(dirname "$0")/.." || exit 1
job=${1:-}
case "$job" in
  daily|weekly) shift ;;
  *) echo "usage: tools/scheduled.sh daily | weekly [weekly.py options]" >&2; exit 2 ;;
esac

# Take the run lock first: this script runs itself again while holding it.
[ -n "${VS_RUN_LOCK_HELD:-}" ] || exec tools/one_at_a_time.sh "$job" /bin/sh tools/scheduled.sh "$job" "$@"

PY=.venv/bin/python
echo "=== $(date '+%Y-%m-%d %H:%M:%S') $job"
if [ "$job" = daily ]; then
  tools/update.sh core watchlist && tools/publish_site.sh
else
  "$PY" tools/weekly.py "$@"
fi
status=$?
"$PY" tools/prune_reports.py --keep 15
echo "=== $(date '+%Y-%m-%d %H:%M:%S') $job finished (exit $status)"
exit $status

#!/bin/sh
# The scheduled jobs. launchd runs them (~/Library/LaunchAgents/com.valuescreener.daily.plist and .weekly.plist), and
# you can run them by hand the same way:
#   tools/scheduled.sh daily               Mon–Fri 09:30   prices, price history and the core and watchlist reports,
#                                                          then the site is published if they all succeeded
#   tools/scheduled.sh weekly [options]    Sat 10:00       tools/weekly.py (options go to it), which publishes the
#                                                          site as its last step
# launchd also starts each job at later slots (daily: hourly to 13:30; weekly: Sat 12:00, 14:00 and 16:00, Sun 12:00
# and 14:00). A slot runs only if the job has not yet succeeded today (daily) or this week (weekly), the Mac is fully
# awake (not asleep or in a background wake) and Yahoo answers – see tools/ready_to_run.sh; a skipped slot just
# waits for the next one.
# Each then deletes the old dated files in output/ and keeps the last 30 runs in each log (tools/prune_reports.py).
# The jobs run one at a time (tools/one_at_a_time.sh): one that finds the other running waits for it to finish.
set -u
cd "$(dirname "$0")/.." || exit 1
job=${1:-}
case "$job" in
  daily|weekly) shift ;;
  *) echo "usage: tools/scheduled.sh daily | weekly [weekly.py options]" >&2; exit 2 ;;
esac

# launchd's runs check first that the job is due and can run (tools/ready_to_run.sh); a skip is one line in the log.
if [ -z "${VS_RUN_LOCK_HELD:-}" ] && [ -n "${VS_SCHEDULED:-}" ]; then
  why=$(tools/ready_to_run.sh "$job") || { echo "$(date '+%Y-%m-%d %H:%M:%S') $job $why"; exit 0; }
fi
# Take the run lock: this script runs itself again while holding it.
[ -n "${VS_RUN_LOCK_HELD:-}" ] || exec tools/one_at_a_time.sh "$job" /bin/sh tools/scheduled.sh "$job" "$@"

PY=.venv/bin/python
echo "=== $(date '+%Y-%m-%d %H:%M:%S') $job"
if [ "$job" = daily ]; then
  tools/update.sh core watchlist && tools/publish_site.sh
else
  "$PY" tools/weekly.py "$@"
fi
status=$?
# Done for today / this week, so later slots skip (tools/ready_to_run.sh): the daily job when it succeeded (a failed
# one is tried again at the next slot); the weekly one when it ran – one failed step is in the brief, not worth a
# second full run.
if [ "$job" = daily ] && [ "$status" -eq 0 ]; then
  date '+%Y-%m-%d' > output/.done-daily
elif [ "$job" = weekly ]; then
  date '+%G-W%V' > output/.done-weekly
fi
"$PY" tools/prune_reports.py --keep 15
echo "=== $(date '+%Y-%m-%d %H:%M:%S') $job finished (exit $status)"
# a failed job says so on screen, not only in the log (VS_NO_NOTIFY=1 stops it)
if [ "$status" -ne 0 ] && [ -z "${VS_NO_NOTIFY:-}" ]; then
  osascript -e "display notification \"The $job job failed (exit $status) – see output/logs/$job.log\" with title \"Value Screener\"" \
    >/dev/null 2>&1
fi
exit $status

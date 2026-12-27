#!/bin/sh
# Whether a scheduled job should start now:   tools/ready_to_run.sh daily|weekly
# Exit 0 = go. Exit 1 = skip, with the reason on stdout; launchd starts the job again at its next time slot.
#   - already done: the job succeeded today (daily) or this week (weekly) – output/.done-<job> holds when
#   - asleep: the lid is closed with no external display, so the Mac only wakes for seconds at a time and a run
#     would crawl for hours (Friday 25 Dec 2026: 9½ hours)
#   - offline: Yahoo Finance does not answer
# Only for launchd's runs (VS_SCHEDULED=1, set in the two plists); a run by hand always goes ahead.
# Tests set VS_DONE_DIR, VS_LID (open/closed) and VS_PROBE_URL.
set -u
job=${1:?usage: tools/ready_to_run.sh daily|weekly}
ROOT=$(cd "$(dirname "$0")/.." && pwd)
DONE_DIR=${VS_DONE_DIR:-$ROOT/output}

period() {   # the period one successful run covers
  if [ "$job" = weekly ]; then date '+%G-W%V'; else date '+%Y-%m-%d'; fi
}

if [ "$(cat "$DONE_DIR/.done-$job" 2>/dev/null)" = "$(period)" ]; then
  echo "skipped: the $job job already ran for $(period)"
  exit 1
fi

lid=${VS_LID:-}
if [ -z "$lid" ]; then
  state=$(ioreg -r -k AppleClamshellState -d 1 2>/dev/null)
  if echo "$state" | grep -q '"AppleClamshellState" = Yes' && echo "$state" | grep -q '"AppleClamshellCausesSleep" = Yes'; then
    lid=closed
  else
    lid=open
  fi
fi
if [ "$lid" = closed ]; then
  echo "skipped: the lid is closed (the Mac is asleep) – trying again at the next slot"
  exit 1
fi

if ! curl -s -m 20 -o /dev/null "${VS_PROBE_URL:-https://query1.finance.yahoo.com/}"; then
  echo "skipped: Yahoo Finance does not answer (offline?) – trying again at the next slot"
  exit 1
fi
exit 0

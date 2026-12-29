#!/bin/sh
# Whether a scheduled job should start now:   tools/ready_to_run.sh daily|weekly
# Exit 0 = go. Exit 1 = skip, with the reason on stdout; launchd starts the job again at its next time slot.
#   - already done: the job succeeded today (daily) or this week (weekly) – output/.done-<job> holds when
#   - asleep: the Mac is not fully awake – the lid is closed, or it woke only for a background check (a "dark
#     wake": a few seconds every quarter hour, no display). A run then crawls (25 Dec 2026: 9½ hours; 29 Dec: 19
#     minutes, the upload alone 14) – so the job waits for a slot when someone is using the Mac
#   - offline: Yahoo Finance does not answer
# Only for launchd's runs (VS_SCHEDULED=1, set in the two plists); a run by hand always goes ahead.
# Tests set VS_DONE_DIR, VS_WAKE (full/dark) and VS_PROBE_URL.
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

wake=${VS_WAKE:-}
if [ -z "$wake" ]; then   # a full wake has graphics; a dark wake (or a closed lid's) only CPU and network
  if pmset -g systemstate 2>/dev/null | grep -q 'Capabilities are:.*Graphics'; then wake=full; else wake=dark; fi
fi
if [ "$wake" != full ]; then
  echo "skipped: the Mac is not fully awake (lid closed, or a background wake) – trying again at the next slot"
  exit 1
fi

if ! curl -s -m 20 -o /dev/null "${VS_PROBE_URL:-https://query1.finance.yahoo.com/}"; then
  echo "skipped: Yahoo Finance does not answer (offline?) – trying again at the next slot"
  exit 1
fi
exit 0

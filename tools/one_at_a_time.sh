#!/bin/sh
# Runs a command while holding the screener's run lock (output/.run.lock), so two jobs that write output/, web/data/
# or the price database never run at the same time:
#   tools/one_at_a_time.sh LABEL COMMAND [ARGS...]
# If another run holds the lock, this waits for it to finish – up to VS_LOCK_WAIT seconds (default 4 hours) – and
# then gives up with exit status 75, without running the command. A lock whose run has died (a crash, a restart) is
# noticed, because its process is gone, and taken over. Inside a run that holds the lock (VS_RUN_LOCK_HELD is set),
# the command just runs, so a locked job can call another one.
# Otherwise it exits with the command's own exit status.
set -u
[ $# -ge 2 ] || { echo "usage: tools/one_at_a_time.sh LABEL COMMAND [ARGS...]" >&2; exit 2; }
label=$1
shift
[ -n "${VS_RUN_LOCK_HELD:-}" ] && exec "$@"

ROOT=$(cd "$(dirname "$0")/.." && pwd)
LOCK=${VS_LOCK:-$ROOT/output/.run.lock}
WAIT_MAX=${VS_LOCK_WAIT:-14400}
POLL=${VS_LOCK_POLL:-30}
mkdir -p "$(dirname "$LOCK")"

stamp() { date '+%Y-%m-%d %H:%M:%S'; }
holder() { cat "$LOCK/label" 2>/dev/null || echo "another"; }

# The lock is stale when its process is gone – or, with no pid written, when it is over a minute old (its run died
# between taking the lock and writing its pid).
stale() {
  pid=$(cat "$LOCK/pid" 2>/dev/null)
  if [ -n "$pid" ]; then
    ! kill -0 "$pid" 2>/dev/null
  else
    [ -d "$LOCK" ] && [ -n "$(find "$LOCK" -maxdepth 0 -mmin +1 2>/dev/null)" ]
  fi
}

start=$(date +%s)
said=
while ! mkdir "$LOCK" 2>/dev/null; do
  # Only one waiting job may take a stale lock over: two removing it at once could remove the new holder's lock.
  if stale && mkdir "$LOCK.takeover" 2>/dev/null; then
    if stale; then
      echo "$(stamp) $label: taking over the lock of the $(holder) run, which is no longer running"
      rm -rf "$LOCK"
    fi
    rmdir "$LOCK.takeover"
    continue
  fi
  if [ $(( $(date +%s) - start )) -ge "$WAIT_MAX" ]; then
    echo "$(stamp) $label: not run – the $(holder) run still holds the lock after ${WAIT_MAX}s ($LOCK)"
    exit 75
  fi
  if [ -z "$said" ]; then
    echo "$(stamp) $label: waiting for the $(holder) run to finish"
    said=1
  fi
  sleep "$POLL"
done
echo $$ > "$LOCK/pid"
echo "$label" > "$LOCK/label"
trap 'rm -rf "$LOCK"' EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM

VS_RUN_LOCK_HELD=1 "$@"
status=$?
exit $status

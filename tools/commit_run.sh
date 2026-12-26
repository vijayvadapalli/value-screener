#!/bin/sh
# Commit what a run changed in the inputs – prices and figures in the company files, long-term price series, ETF
# holdings – as one commit of its own, so code changes never get mixed in. Publishing needs no commit: the jobs upload
# the site themselves (tools/publish_site.sh), and the page data (web/data/) is not in git.
#
# Usage: tools/commit_run.sh            commit the run's files (message: "Run 25 Dec 2026: prices and figures")
#        tools/commit_run.sh --push     ... and push
#        tools/commit_run.sh --dry-run  show what would be committed and what is left out
#
# Anything else that changed (code, tests, docs, list files, config) is left out and listed: commit it yourself,
# separately, with a message that says what changed.
set -e
cd "$(dirname "$0")/.."

push=0 dry=0
for a in "$@"; do
  case $a in
    --push) push=1 ;;
    --dry-run) dry=1 ;;
    *) echo "unknown option: $a" >&2; exit 2 ;;
  esac
done

# Refuse if something is already staged: it would ride along in the run commit.
if ! git diff --cached --quiet; then
  echo "Something is already staged – commit or unstage it first (git restore --staged .):" >&2
  git diff --cached --name-only | sed 's/^/  /' >&2
  exit 1
fi

# git pathspecs, not shell globs: a shell glob would also name the ignored data/portfolio/companies, which
# git add refuses
run_changes=$(git status --porcelain -- data/companies ':(glob)data/*/companies/**' data/longterm data/etfs)
other_changes=$(git status --porcelain -- . ':(exclude)data/companies' \
  ':(exclude,glob)data/*/companies/**' ':(exclude)data/longterm' ':(exclude)data/etfs')

if [ -z "$run_changes" ]; then
  echo "No run output to commit."
else
  n=$(printf '%s\n' "$run_changes" | wc -l | tr -d ' ')
  msg="Run $(date '+%-d %b %Y'): prices and figures"
  if [ $dry = 1 ]; then
    echo "Would commit $n file(s) as \"$msg\":"
    printf '%s\n' "$run_changes" | awk '{print $2}' | sed -E 's#/[^/]+$#/#' | sort | uniq -c | sed 's/^/ /'
  else
    git add -A -- data/companies ':(glob)data/*/companies/**' data/longterm data/etfs
    git commit -q -m "$msg"
    echo "Committed $n file(s): $(git log -1 --format='%h %s')"
  fi
fi

if [ -n "$other_changes" ]; then
  echo
  echo "Left out – not run output, commit these yourself:"
  printf '%s\n' "$other_changes" | sed 's/^/  /'
fi

if [ $push = 1 ] && [ $dry = 0 ] && [ -n "$run_changes" ]; then
  git push -q && echo "Pushed."
fi

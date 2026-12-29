#!/bin/sh
# Prices, price history and the core, watchlist, oil and tech reports.
# Usage: tools/update.sh            (all four)
#        tools/update.sh core tech  (only these lists)
set -e
cd "$(dirname "$0")/.."
PY=.venv/bin/python

LISTS=${*:-core watchlist oil tech}

$PY tools/update_prices.py        # share prices for core, watchlist, tech, oil (into output/prices.sqlite)
# price history for the charts of these lists and the research symbols; the other lists' (Nifty, Midcap, miners, US)
# is refreshed by the weekly job, which is the only one that rebuilds their pages
$PY tools/update_history.py --lists "$(echo $LISTS | tr ' ' ,)"

for list in $LISTS; do
  echo "== $list"
  $PY -m valuescreen run --list "$list" --live-metals --alerts   # share prices: the closes stored above; a Mac
                                                                 # notification for each move into or out of a zone
done

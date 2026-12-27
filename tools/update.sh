#!/bin/sh
# Prices, price history and the core, watchlist, oil and tech reports.
# Usage: tools/update.sh            (all four)
#        tools/update.sh core tech  (only these lists)
set -e
cd "$(dirname "$0")/.."
PY=.venv/bin/python

$PY tools/update_prices.py        # share prices for core, watchlist, tech, oil (into output/prices.sqlite)
$PY tools/update_history.py       # price history for the charts

for list in ${@:-core watchlist oil tech}; do
  echo "== $list"
  $PY -m valuescreen run --list "$list" --live-metals --alerts   # share prices: the closes stored above; a Mac
                                                                 # notification for each move into or out of a zone
done

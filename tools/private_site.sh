#!/bin/sh
# The private pages – the research report and the decision logs – in a local build of the whole site, on this Mac only:
#   tools/private_site.sh            build it and open it at http://127.0.0.1:4174 (Ctrl-C stops the server)
#   tools/private_site.sh --build    build only
# It is the public site plus the private pages from web/data-private/ (written by tools/research.py and the buy-zone
# lists' runs), built to output/private/site/ – git-ignored, and never web/build/, the folder publish_site.sh uploads.
# The server answers this Mac only (127.0.0.1).
set -eu
cd "$(dirname "$0")/.."
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
PORT=${VS_PRIVATE_PORT:-4174}

if [ ! -d web/data-private ]; then
  echo "No private pages yet: run python tools/research.py, or a list with a buy zone (python -m valuescreen run --list core)"
  exit 1
fi

cd web
if [ ! -d node_modules ] || [ package-lock.json -nt node_modules ]; then
  npm ci --silent
fi
VS_PRIVATE_DIR=data-private npm run build --silent
cd ..
echo "Built output/private/site/"
[ "${1:-}" = "--build" ] && exit 0

(sleep 1 && open "http://127.0.0.1:$PORT/") >/dev/null 2>&1 &
exec node web/scripts/serve.mjs output/private/site "$PORT"

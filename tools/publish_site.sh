#!/bin/sh
# Build the site from the page data in web/data/ and upload it to Cloudflare – no commit needed. The daily and weekly
# jobs run this after a successful run; run it yourself after changing the app or the Python that writes the data.
#
# Usage: tools/publish_site.sh            build, check, upload
#        tools/publish_site.sh --dry-run  build and check, upload nothing
#
# The Cloudflare API token and account ID come from the macOS Keychain (or from CLOUDFLARE_API_TOKEN and
# CLOUDFLARE_ACCOUNT_ID if they are set). Store them once – each command asks for the value, so it never appears in
# your shell history:
#   security add-generic-password -U -a "$USER" -s value-screener-cloudflare-token -w
#   security add-generic-password -U -a "$USER" -s value-screener-cloudflare-account -w
#
# It refuses to publish when a report's data is missing (every report in web/src/lib/reports.ts must have its file), so
# a half-written or empty web/data/ never replaces the live site. The build reads web/data/ only: nothing private
# (web/data-private/, output/private/) can reach it – the private pages exist only in tools/private_site.sh's build,
# and it refuses to upload a build that has any (a private/ folder, or a page showing the private banner).
set -e
cd "$(dirname "$0")/.."
PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"   # launchd starts with a bare PATH; Node is installed here

dry=0
for a in "$@"; do
  case $a in
    --dry-run) dry=1 ;;
    *) echo "unknown option: $a" >&2; exit 2 ;;
  esac
done

command -v node >/dev/null || { echo "Node is not installed (or not on the PATH)" >&2; exit 1; }

# 1. every report has its data
missing=$(grep -o "data: '[^']*'" web/src/lib/reports.ts | sed "s/data: '\(.*\)'/\1/" | while read -r f; do
  [ -f "web/data/$f" ] || echo "web/data/$f"
done)
if [ -n "$missing" ]; then
  echo "Not publishing – these reports have no data (run them first):" >&2
  echo "$missing" | sed 's/^/  /' >&2
  exit 1
fi

# 2. build (installs the packages first when package-lock.json changed); a broken link fails the build
cd web
if [ ! -d node_modules ] || [ package-lock.json -nt node_modules/.package-lock.json ]; then
  npm ci --no-audit --no-fund
fi
env -u VS_PRIVATE_DIR npm run build --silent   # the published build: never the private pages
cd ..

# 3. nothing private in what would be uploaded
if [ -e web/build/private ] || grep -rqsE --include='*.html' 'class="private[ "]' web/build; then
  echo "Not publishing – web/build/ has private pages in it. Rebuild without VS_PRIVATE_DIR." >&2
  exit 1
fi

if [ $dry = 1 ]; then
  echo "Built web/build/ ($(find web/build -type f | wc -l | tr -d ' ') files) – not uploaded (--dry-run)."
  exit 0
fi

# 4. upload
secret() { security find-generic-password -a "$USER" -s "$1" -w 2>/dev/null || true; }
CLOUDFLARE_API_TOKEN=${CLOUDFLARE_API_TOKEN:-$(secret value-screener-cloudflare-token)}
CLOUDFLARE_ACCOUNT_ID=${CLOUDFLARE_ACCOUNT_ID:-$(secret value-screener-cloudflare-account)}
if [ -z "$CLOUDFLARE_API_TOKEN" ] || [ -z "$CLOUDFLARE_ACCOUNT_ID" ]; then
  echo "Not publishing – no Cloudflare API token or account ID: store them in the Keychain (see the top of $0)." >&2
  exit 1
fi
export CLOUDFLARE_API_TOKEN CLOUDFLARE_ACCOUNT_ID
WRANGLER_SEND_METRICS=false web/node_modules/.bin/wrangler deploy
echo "Published $(date '+%-d %b %Y %H:%M')"

#!/usr/bin/env bash
# Playwright (TypeScript) against the store's API, with no browser.
# Uses DEMO_URL if set; otherwise Playwright starts a local server.
# These are API tests, not one of the purchase suites, so finish(), which allows
# the purchase and nothing else, isn't used here.
SUITE=playwright-api
source "$(dirname "$0")/lib/common.sh"
cd "$SUITE_DIR"
[ -d node_modules ] || npm ci --no-audit --no-fund
log "Running the Playwright API tests"
set +e
ALLURE_RESULTS_DIR="$RESULTS" npx playwright test "$@"
code=$?
set -e
python3 "$REPO/ci/lib/status.py" --suite "$SUITE" --results "$RESULTS" \
  --out "$OUT_DIR/status/$SUITE.json" --exit-code "$code" || true
exit "$code"

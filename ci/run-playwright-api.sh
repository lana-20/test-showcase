#!/usr/bin/env bash
# Playwright (TypeScript) against the store's API, with no browser.
# Uses DEMO_URL if set; otherwise Playwright starts a local server.
SUITE=playwright-api
source "$(dirname "$0")/lib/common.sh"
source "$REPO/ci/lib/api.sh"
cd "$SUITE_DIR"
[ -d node_modules ] || npm ci --no-audit --no-fund
log "Running the API tests with Playwright"
set +e
ALLURE_RESULTS_DIR="$RESULTS" npx playwright test
code=$?
set -e
finish_api $code

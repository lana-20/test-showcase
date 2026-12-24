#!/usr/bin/env bash
# Playwright (TypeScript) against the demo app.
# Uses DEMO_URL if set (Compose, Kubernetes); otherwise Playwright starts a local server.
# SHOWCASE_SHARD=purchase or store runs that shard; without it, all six tests.
SUITE=playwright
source "$(dirname "$0")/lib/common.sh"
cd "$SUITE_DIR"
[ -d node_modules ] || npm ci --no-audit --no-fund
log "Running Playwright: ${SHARD:-all six tests}"
set +e
ALLURE_RESULTS_DIR="$RESULTS" npx playwright test ${SHARD:+"tests/$SHARD.spec.ts"}
code=$?
set -e
finish $code

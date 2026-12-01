#!/usr/bin/env bash
# Playwright (TypeScript) against the demo app.
# Uses DEMO_URL if set (Compose, Kubernetes); otherwise Playwright starts a local server.
SUITE=playwright
source "$(dirname "$0")/lib/common.sh"
cd "$SUITE_DIR"
[ -d node_modules ] || npm ci --no-audit --no-fund
SHARD_ARGS=()
if [ -n "$SHARD" ]; then
  # Playwright's own sharding: this job runs its part of the tests. A blob
  # report per shard is merged into one HTML report later.
  SHARD_ARGS=(--shard="$SHARD")
  export PLAYWRIGHT_BLOB_DIR="$OUT_DIR/blob/$RESULTS_NAME"
fi
log "Running Playwright${SHARD:+ shard $SHARD}"
set +e
ALLURE_RESULTS_DIR="$RESULTS" npx playwright test ${SHARD_ARGS[@]+"${SHARD_ARGS[@]}"}
code=$?
set -e
finish $code

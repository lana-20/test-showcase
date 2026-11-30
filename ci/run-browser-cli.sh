#!/usr/bin/env bash
# playwright-cli and the vibium CLI, driven by test code with no model, against
# the demo app and its planted-bug variants; plus the control tests that run
# the scripted Playwright suite against the same variants.
SUITE=browser-cli
source "$(dirname "$0")/lib/common.sh"
unset VIBIUM_BIN_PATH   # the pinned vibium from node_modules, not a dev build
(cd "$REPO/suites/playwright" && { [ -d node_modules ] || npm ci --no-audit --no-fund; })
cd "$SUITE_DIR"
[ -d node_modules ] || npm ci --no-audit --no-fund
log "Running the browser CLI suite"
set +e
ALLURE_RESULTS_DIR="$RESULTS" npx playwright test
code=$?
set -e
finish $code

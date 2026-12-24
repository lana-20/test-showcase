# Sourced by ci/run-playwright-cli.sh and ci/run-vibium-cli.sh, with BROWSER_CLI
# set: the six tests through one CLI, run by test code with no model. Both suites
# share suites/browser-cli and report under their own name.
SUITE=browser-cli
SHOWCASE_RESULTS_NAME="$BROWSER_CLI_SUITE"
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"
unset VIBIUM_BIN_PATH   # the pinned vibium from node_modules, not a dev build
cd "$SUITE_DIR"
[ -d node_modules ] || npm ci --no-audit --no-fund
log "Running the $BROWSER_CLI suite"
set +e
BROWSER_CLI="$BROWSER_CLI" ALLURE_RESULTS_DIR="$RESULTS" npx playwright test
code=$?
set -e
finish $code

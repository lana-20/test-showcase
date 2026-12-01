#!/usr/bin/env bash
# The Selenium MCP server (@angiejones/mcp-selenium), driven over stdio by the Python MCP SDK.
SUITE=selenium-mcp
source "$(dirname "$0")/lib/common.sh"
cd "$SUITE_DIR"
[ -x node_modules/.bin/mcp-selenium ] || npm ci --no-audit --no-fund
PY="${PYTHON:-python3}"
"$PY" -c "import mcp, xdist, allure, pytest_split" 2>/dev/null || "$PY" -m pip install -q -r requirements.txt
SPLIT_ARGS=()
if [ -n "$SHARD" ]; then
  # pytest-split: this job runs its group of the tests, balanced by the
  # durations in .test_durations (regenerate with --store-durations). Each
  # group still runs in parallel with pytest-xdist.
  SPLIT_ARGS=(--splits "$SHARD_COUNT" --group "$SHARD_INDEX" --splitting-algorithm least_duration)
fi
log "Running Selenium MCP suite${SHARD:+ group $SHARD}"
set +e
"$PY" -m pytest --alluredir="$RESULTS" --clean-alluredir ${SPLIT_ARGS[@]+"${SPLIT_ARGS[@]}"}
code=$?
set -e
finish $code

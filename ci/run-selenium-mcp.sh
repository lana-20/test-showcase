#!/usr/bin/env bash
# The Selenium MCP server (@angiejones/mcp-selenium), driven over stdio by the Python MCP SDK.
# SHOWCASE_SHARD=store runs the tests around the purchase instead of the purchase.
SUITE=selenium-mcp
source "$(dirname "$0")/lib/common.sh"
cd "$SUITE_DIR"
[ -x node_modules/.bin/mcp-selenium ] || npm ci --no-audit --no-fund
PY="${PYTHON:-python3}"
"$PY" -c "import mcp, allure, pytest_asyncio" 2>/dev/null || "$PY" -m pip install -q -r requirements.txt
log "Running Selenium MCP suite: ${SHARD:-purchase}"
set +e
"$PY" -m pytest "tests/test_${SHARD:-purchase}.py" --alluredir="$RESULTS" --clean-alluredir
code=$?
set -e
finish $code

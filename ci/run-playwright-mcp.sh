#!/usr/bin/env bash
# The Playwright MCP server (@playwright/mcp), driven over stdio by the Python MCP SDK.
SUITE=playwright-mcp
source "$(dirname "$0")/lib/common.sh"
cd "$SUITE_DIR"
[ -x node_modules/.bin/playwright-mcp ] || npm ci --no-audit --no-fund
PY="${PYTHON:-python3}"
"$PY" -c "import mcp, allure, pytest_asyncio" 2>/dev/null || "$PY" -m pip install -q -r requirements.txt
log "Running Playwright MCP suite"
set +e
"$PY" -m pytest --alluredir="$RESULTS" --clean-alluredir
code=$?
set -e
finish $code

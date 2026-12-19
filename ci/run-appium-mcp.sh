#!/usr/bin/env bash
# The Appium MCP server (appium-mcp), driven over stdio by the Python MCP SDK,
# against Morpho Market on a booted Android emulator. appium-mcp needs Node 24.22
# or later; NODE_BIN can point at one.
SUITE=appium-mcp
source "$(dirname "$0")/lib/common.sh"
cd "$SUITE_DIR"
export APP_PATH="${APP_PATH:-$REPO/apps/MorphoMarket-android.apk}"
[ -f "$APP_PATH" ] || "$REPO/ci/android/fetch-apk.sh" morpho-market
"$REPO/ci/android/quiet-system-dialogs.sh"   # no launcher ANR dialog over the app
[ -f node_modules/appium-mcp/dist/index.js ] || npm ci --no-audit --no-fund
PY="${PYTHON:-python3}"
"$PY" -c "import mcp, allure, pytest_asyncio" 2>/dev/null || "$PY" -m pip install -q -r requirements.txt
log "Running Appium MCP suite"
set +e
"$PY" -m pytest --alluredir="$RESULTS" --clean-alluredir
code=$?
set -e
finish $code

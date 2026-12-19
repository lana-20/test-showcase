#!/usr/bin/env bash
# The Mobilewright MCP server, driven over stdio by the Python MCP SDK, buying from
# Morpho Market on a booted Android emulator. Run one Mobilewright suite at a
# time on a machine: they share a local helper process.
SUITE=mobilewright-mcp
source "$(dirname "$0")/lib/common.sh"
source "$REPO/ci/lib/mobilewright.sh"
PY="${PYTHON:-python3}"
"$PY" -c "import mcp, allure, pytest_asyncio" 2>/dev/null || "$PY" -m pip install -q -r requirements.txt
log "Running Mobilewright MCP suite"
set +e
"$PY" -m pytest --alluredir="$RESULTS" --clean-alluredir
code=$?
set -e
finish $code

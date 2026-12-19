#!/usr/bin/env bash
# The `mobilewright-cli` command line, run by pytest with no model, buying from
# Morpho Market on a booted Android emulator. Run one Mobilewright suite at a
# time on a machine: they share a local helper process.
SUITE=mobilewright-cli
source "$(dirname "$0")/lib/common.sh"
source "$REPO/ci/lib/mobilewright.sh"
PY="${PYTHON:-python3}"
"$PY" -c "import allure" 2>/dev/null || "$PY" -m pip install -q -r requirements.txt
log "Running Mobilewright CLI suite"
set +e
"$PY" -m pytest --alluredir="$RESULTS" --clean-alluredir
code=$?
set -e
finish $code

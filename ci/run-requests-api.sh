#!/usr/bin/env bash
# Python Requests (pytest) against the store's API.
# Uses DEMO_URL if set; otherwise starts the store here.
SUITE=requests-api
source "$(dirname "$0")/lib/common.sh"
source "$REPO/ci/lib/api.sh"
cd "$SUITE_DIR"
PY="${PYTHON:-python3}"
"$PY" -c "import requests, allure" 2>/dev/null || "$PY" -m pip install -q -r requirements.txt
serve_store 4175
log "Running the API tests with Requests at $DEMO_URL"
set +e
"$PY" -m pytest --alluredir="$RESULTS" --clean-alluredir
code=$?
set -e
finish_api $code

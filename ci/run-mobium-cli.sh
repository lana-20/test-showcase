#!/usr/bin/env bash
# The `mobium` command line, run by pytest with no model, against Morpho Market on a
# booted Android emulator.
SUITE=mobium-cli
source "$(dirname "$0")/lib/common.sh"
cd "$SUITE_DIR"
export APP_PATH="${APP_PATH:-$REPO/apps/MorphoMarket-android.apk}"
[ -f "$APP_PATH" ] || "$REPO/ci/android/fetch-apk.sh" morpho-market
command -v "${MOBIUM_BIN:-mobium}" >/dev/null || "$REPO/ci/android/install-mobium.sh"
"$REPO/ci/android/quiet-system-dialogs.sh"   # no launcher ANR dialog over the app
PY="${PYTHON:-python3}"
"$PY" -c "import allure" 2>/dev/null || "$PY" -m pip install -q -r requirements.txt
log "Running Mobium CLI suite"
set +e
"$PY" -m pytest --alluredir="$RESULTS" --clean-alluredir
code=$?
set -e
finish $code

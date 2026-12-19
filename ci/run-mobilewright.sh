#!/usr/bin/env bash
# Mobilewright's own test runner and API, buying from Morpho Market on a booted
# Android emulator. Run one Mobilewright suite at a time on a machine: they
# share a local helper process.
SUITE=mobilewright
source "$(dirname "$0")/lib/common.sh"
source "$REPO/ci/lib/mobilewright.sh"
log "Running Mobilewright suite"
set +e
ALLURE_RESULTS_DIR="$RESULTS" npx mobilewright test
code=$?
set -e
finish $code

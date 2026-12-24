#!/usr/bin/env bash
# REST Assured (Java, JUnit 5) against the store's API.
# Uses DEMO_URL if set; otherwise starts the store here.
SUITE=rest-assured-api
source "$(dirname "$0")/lib/common.sh"
source "$REPO/ci/lib/api.sh"
cd "$SUITE_DIR"
serve_store 4176
# An image that already holds every file sets MAVEN_OFFLINE=1.
offline=""
[ "${MAVEN_OFFLINE:-}" = 1 ] && offline="-o"
log "Running the API tests with REST Assured at $DEMO_URL"
set +e
./mvnw -B -ntp $offline test -Dallure.results.directory="$RESULTS"
code=$?
set -e
finish_api $code

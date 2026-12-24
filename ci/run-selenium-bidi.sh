#!/usr/bin/env bash
# Selenium WebDriver BiDi (Java, JUnit 5): the six tests on Chrome, then on Firefox and
# Edge. Chrome's run is the suite's result, since the other web suites use Chrome or
# Chromium; Firefox and Edge report as selenium-bidi-firefox and selenium-bidi-edge.
#   SELENIUM_REMOTE_URL  a Selenium Grid (CI: the hub Service on kind); unset = local browsers
#   DEMO_URL             the demo app as the browsers see it; unset = serve demo-app here on :8080
#   BROWSERS             default chrome,firefox,edge
SUITE=selenium-bidi
source "$(dirname "$0")/lib/common.sh"
if [ -z "${DEMO_URL:-}" ]; then
  node "$REPO/demo-app/serve.mjs" 8080 >/dev/null 2>&1 &
  server=$!
  trap 'kill $server 2>/dev/null || true' EXIT
  export DEMO_URL=http://127.0.0.1:8080/
  for _ in $(seq 1 50); do curl -fsS "$DEMO_URL" >/dev/null 2>&1 && break; sleep 0.2; done
fi
cd "$SUITE_DIR"
worst=0
# The image sets MAVEN_OFFLINE=1: every file is already in ~/.m2, so a run
# there never reaches Maven Central.
offline=""
[ "${MAVEN_OFFLINE:-}" = 1 ] && offline="-o"
for browser in $(printf '%s' "${BROWSERS:-chrome,firefox,edge}" | tr ',' ' '); do
  case "$browser" in
    chrome) report_as "$SUITE" ;;
    firefox | edge) report_as "$SUITE-$browser" ;;
    *) echo "unknown browser in BROWSERS: $browser" >&2; exit 2 ;;
  esac
  log "Running Selenium BiDi on $browser via ${SELENIUM_REMOTE_URL:-a local browser}, app at $DEMO_URL"
  code=0
  BROWSER="$browser" ./mvnw -B -ntp $offline test -Dallure.results.directory="$RESULTS" || code=$?
  report "$code" || worst=1
done
exit "$worst"

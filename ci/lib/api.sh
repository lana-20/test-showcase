# Sourced by ci/run-*-api.sh after common.sh. The API suites run the shared API
# tests instead of the purchase, so they finish with finish_api, not finish.

# Starts the store and its API on DEMO_PORT, unless DEMO_URL points at one already.
serve_store() {
  [ -z "${DEMO_URL:-}" ] || return 0
  local port="${DEMO_PORT:-$1}"
  node "$REPO/demo-app/serve.mjs" "$port" >/dev/null &
  server=$!
  trap 'kill $server 2>/dev/null || true' EXIT
  export DEMO_URL="http://127.0.0.1:$port/"
  for _ in $(seq 1 50); do
    sleep 0.1
    # Gone already: the port is taken, and whatever answers there isn't this store.
    kill -0 "$server" 2>/dev/null || { echo "the store could not start on port $port" >&2; exit 2; }
    curl -fsS "${DEMO_URL}api/products" >/dev/null 2>&1 && return 0
  done
  echo "the store did not answer at $DEMO_URL" >&2
  exit 2
}

# Checks that the run was the shared tests, writes its status, and exits.
finish_api() {
  local code=$1
  python3 "$REPO/ci/lib/check_api.py" "$RESULTS" || [ "$code" -ne 0 ] || code=1
  python3 "$REPO/ci/lib/status.py" --suite "$RESULTS_NAME" --results "$RESULTS" \
    --out "$OUT_DIR/status/$RESULTS_NAME.json" --exit-code "$code" || true
  exit "$code"
}

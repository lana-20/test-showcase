# Sourced by ci/run-<suite>.sh. Sets REPO, OUT_DIR and RESULTS, and gives
# finish(), which checks that the run was the six tests every UI suite runs, writes
# the status JSON and passes the test exit code on.
#   SHOWCASE_SHARD  the part of a sharded suite to run: purchase, or store for the
#                   five tests around it. Unset, a suite runs all six.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
OUT_DIR="${OUT_DIR:-$REPO/out}"
SUITE_DIR="$REPO/suites/$SUITE"

SHARD="${SHOWCASE_SHARD:-}"
case "$SHARD" in
  "" | purchase | store) ;;
  *) echo "unknown shard in SHOWCASE_SHARD: $SHARD" >&2; exit 2 ;;
esac

log() { printf '\n\033[1m[%s] %s\033[0m\n' "$SUITE" "$*"; }

# Where this run's results go. Starts clean, so a report never mixes two runs.
report_as() {
  RESULTS_NAME="$1"
  RESULTS="$OUT_DIR/allure-results/$RESULTS_NAME"
  mkdir -p "$RESULTS" "$OUT_DIR/status"
  find "$RESULTS" -mindepth 1 -delete
}
# A run can report under another name, e.g. playwright-k8s for the Kubernetes run.
report_as "${SHOWCASE_RESULTS_NAME:-$SUITE}"

# Checks the run and writes its status. Returns the test exit code, or 1 if the
# tests passed but were not the ones every suite runs, or, in a shard, not that
# shard's. A shard's status is <suite>.shard-<id>.json;
# merge_shards.py makes them the suite's.
report() {
  local code=$1
  python3 "$REPO/ci/lib/check_suite.py" "$RESULTS" ${SHARD:+--shard "$SHARD"} || [ "$code" -ne 0 ] || code=1
  python3 "$REPO/ci/lib/status.py" --suite "$RESULTS_NAME" --results "$RESULTS" \
    --out "$OUT_DIR/status/$RESULTS_NAME${SHARD:+.shard-$SHARD}.json" --exit-code "$code" --purchase || true
  return "$code"
}

finish() {
  local code=0
  report "$1" || code=$?
  exit "$code"
}

#!/usr/bin/env bash
# Mobium's .NET client buying from Morpho Market on a booted Android emulator, under
# NUnit, then under xUnit and MSTest. NUnit's run is the suite's result; the other two
# report as mobium-dotnet-xunit and mobium-dotnet-mstest. RUNNERS picks some of them:
# on CI each has its own job and emulator. Run together, they take turns on one device.
#   SHOWCASE_SHARD=store  the tests around the purchase instead of it, under NUnit alone
SUITE=mobium-dotnet
source "$(dirname "$0")/lib/common.sh"
cd "$SUITE_DIR"
export APP_PATH="${APP_PATH:-$REPO/apps/MorphoMarket-android.apk}"
[ -f "$APP_PATH" ] || "$REPO/ci/android/fetch-apk.sh" morpho-market
command -v mobium >/dev/null || "$REPO/ci/android/install-mobium.sh"
"$REPO/ci/android/quiet-system-dialogs.sh"   # no launcher ANR dialog over the app
export DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1

log "Mobium .NET client source"
./fetch-client.sh

log "dotnet build"
dotnet build MobiumDotnet.sln -c Release

tests=PurchaseTests
if [ "$SHARD" = store ]; then
  tests=StoreTests
  [ "${RUNNERS:=NUnit}" = NUnit ] || { echo "the store shard runs under NUnit, not $RUNNERS" >&2; exit 2; }
fi
worst=0
for runner in ${RUNNERS:-NUnit xUnit MSTest}; do
  case "$runner" in
    NUnit)  project=NUnit;  report_as "$SUITE" ;;
    xUnit)  project=Xunit;  report_as "$SUITE-xunit" ;;
    MSTest) project=MSTest; report_as "$SUITE-mstest" ;;
    *) echo "unknown runner: $runner" >&2; exit 2 ;;
  esac
  config="$OUT_DIR/$RESULTS_NAME.allureConfig.json"
  printf '{"allure":{"directory":"%s"}}\n' "$RESULTS" > "$config"
  log "dotnet test: $runner"
  code=0
  ALLURE_CONFIG="$config" dotnet test "tests/Showcase.Mobium.$project" -c Release --no-build \
    --filter "FullyQualifiedName~.$tests." \
    --logger "trx;LogFileName=$runner${SHARD:+-$SHARD}.trx" --logger "console;verbosity=normal" \
    --results-directory "$OUT_DIR/trx/$SUITE" || code=$?
  report "$code" || worst=1
done
exit "$worst"

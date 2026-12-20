# Sourced by the three Mobilewright run scripts, after common.sh: the store, the
# emulator's name, and no telemetry.
export APP_PATH="${APP_PATH:-$REPO/apps/MorphoMarket-android.apk}"
[ -f "$APP_PATH" ] || "$REPO/ci/android/fetch-apk.sh" morpho-market
"$REPO/ci/android/quiet-system-dialogs.sh"   # no launcher ANR dialog over the app
export ANDROID_SERIAL="${ANDROID_SERIAL:-emulator-5554}"
# Mobilewright names an emulator by its AVD, not by its adb serial, and reaches
# it over the emulator's own link. A device on TCP goes by its address.
case "$ANDROID_SERIAL" in
  *:*) DEVICE_NAME="${DEVICE_NAME:-$ANDROID_SERIAL}" ;;
  *) DEVICE_NAME="${DEVICE_NAME:-$(adb -s "$ANDROID_SERIAL" emu avd name | head -1 | tr -d '\r')}" ;;
esac
export DEVICE_NAME
export DO_NOT_TRACK=1 MOBILEMCP_DISABLE_TELEMETRY=1
cd "$SUITE_DIR"
[ -d node_modules ] || npm ci --no-audit --no-fund

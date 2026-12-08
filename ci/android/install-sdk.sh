#!/usr/bin/env bash
# Installs what ReactiveCircus/android-emulator-runner installs, before it runs,
# so its own sdkmanager calls find everything in place and download nothing.
# Google's download sometimes breaks off ("Premature EOF"), and sdkmanager then
# only warns and exits 0, so each attempt is judged by what is on disk, not by
# the exit code. Up to 3 attempts, 20 s and 40 s apart.
#
#   ci/android/install-sdk.sh <api-level> <target> <arch>
#
# BUILD_TOOLS matches the action's own (37.0.0 in v2.38.0); update both together.
set -uo pipefail
API="${1:?api level}" TARGET="${2:?target}" ARCH="${3:?arch}"
BUILD_TOOLS="${BUILD_TOOLS:-37.0.0}"
SDK="${ANDROID_HOME:?ANDROID_HOME is not set}"
SDKMANAGER="$SDK/cmdline-tools/latest/bin/sdkmanager"
PACKAGES=("build-tools;$BUILD_TOOLS" platform-tools "platforms;android-$API" emulator "system-images;android-$API;$TARGET;$ARCH")
NEEDED=("$SDK/build-tools/$BUILD_TOOLS" "$SDK/platform-tools/adb" "$SDK/platforms/android-$API/android.jar"
        "$SDK/emulator/emulator" "$SDK/system-images/android-$API/$TARGET/$ARCH/system.img")

missing() { for f in "${NEEDED[@]}"; do [ -e "$f" ] || echo "$f"; done; }

yes | "$SDKMANAGER" --licenses > /dev/null 2>&1
for attempt in 1 2 3; do
  echo "Attempt $attempt: sdkmanager --install ${PACKAGES[*]}"
  out="$("$SDKMANAGER" --install "${PACKAGES[@]}" --channel=0 2>&1)"
  code=$?
  gone="$(missing)"
  if [ $code -eq 0 ] && [ -z "$gone" ] && ! grep -q "error occurred\|Premature EOF" <<<"$out"; then
    echo "Installed: ${PACKAGES[*]}"
    exit 0
  fi
  echo "Attempt $attempt did not finish (exit $code)."
  grep -i "warning\|error\|EOF" <<<"$out" | tail -5
  [ -n "$gone" ] && echo "Still missing:" && echo "$gone"
  [ $attempt -lt 3 ] && sleep $((attempt * 20))
done
echo "::error::Android SDK packages did not install after 3 attempts; the emulator cannot start."
exit 1

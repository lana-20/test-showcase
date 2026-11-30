#!/usr/bin/env bash
# Download the pinned MobiumApp APK, the app under test for the Android suites,
# and check its digest (the release's SHA256SUMS lists the same value).
set -euo pipefail
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
VERSION="${MOBIUMAPP_VERSION:-v1.0.0}"
SHA256="${MOBIUMAPP_SHA256:-d683ef43318ecafd2ff505d2cfb03ebbeee16a4e6e631825e734a4bf2e706e51}"
mkdir -p "$REPO/apps"
APK="$REPO/apps/MobiumApp-android.apk"
curl -fsSL -o "$APK" "https://github.com/mobiumdev/mobium-app/releases/download/$VERSION/MobiumApp-android.apk"
echo "$SHA256  $APK" | sha256sum -c - 2>/dev/null || echo "$SHA256  $APK" | shasum -a 256 -c -

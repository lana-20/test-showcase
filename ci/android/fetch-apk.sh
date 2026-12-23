#!/usr/bin/env bash
# Download a pinned app under test and check its digest (the release's
# SHA256SUMS lists the same value).
#   fetch-apk.sh                 MobiumApp, for the Firebase Robo crawl
#   fetch-apk.sh morpho-market   Morpho Market, the store every Android suite tests
set -euo pipefail
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
case "${1:-mobiumapp}" in
  mobiumapp)
    SOURCE=mobiumdev/mobium-app ASSET=MobiumApp-android.apk
    VERSION="${MOBIUMAPP_VERSION:-v1.0.0}"
    SHA256="${MOBIUMAPP_SHA256:-d683ef43318ecafd2ff505d2cfb03ebbeee16a4e6e631825e734a4bf2e706e51}" ;;
  morpho-market)
    SOURCE=mobiumdev/morpho-market ASSET=MorphoMarket-android.apk
    VERSION="${MORPHO_MARKET_VERSION:-v1.0.0}"
    SHA256="${MORPHO_MARKET_SHA256:-370003583e0bccd91619ebbd0f7940c7744da6cef2b3db93774c10a3d1fe3118}" ;;
  *) echo "unknown app: $1" >&2; exit 2 ;;
esac
mkdir -p "$REPO/apps"
APK="$REPO/apps/$ASSET"
# GitHub release downloads fail now and then (a 403 on 2026-12-23): retry
# the download, never a test.
curl -fsSL --retry 4 --retry-delay 5 --retry-all-errors -o "$APK" "https://github.com/$SOURCE/releases/download/$VERSION/$ASSET"
echo "$SHA256  $APK" | sha256sum -c - 2>/dev/null || echo "$SHA256  $APK" | shasum -a 256 -c -

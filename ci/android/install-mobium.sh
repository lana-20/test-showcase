#!/usr/bin/env bash
# Install the pinned Mobium release (linux/amd64), verified against SHA256SUMS.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/mobium-version.sh"
V="${MOBIUM_VERSION#v}"
if ! grep -qx "mobium==$V" "$HERE/../../suites/mobium/requirements.txt"; then
  echo "suites/mobium/requirements.txt does not pin mobium==$V, the version in ci/android/mobium-version.sh" >&2
  exit 1
fi
DEST="${MOBIUM_INSTALL_DIR:-$HOME/.local/bin}"
TMP="$(mktemp -d)"
mkdir -p "$DEST"
ASSET="mobium_${V}_linux_amd64.tar.gz"
BASE="https://github.com/mobiumdev/mobium/releases/download/$MOBIUM_VERSION"
# GitHub release downloads fail now and then: retry them (infra only).
curl -fsSL --retry 4 --retry-delay 5 --retry-all-errors -o "$TMP/$ASSET" "$BASE/$ASSET"
curl -fsSL --retry 4 --retry-delay 5 --retry-all-errors -o "$TMP/SHA256SUMS" "$BASE/SHA256SUMS"
(cd "$TMP" && grep " $ASSET\$" SHA256SUMS | sha256sum -c -)
tar -xzf "$TMP/$ASSET" -C "$TMP"
install -m 0755 "$(find "$TMP" -type f -name mobium | head -1)" "$DEST/mobium"
echo "$DEST" >> "${GITHUB_PATH:-/dev/null}"
"$DEST/mobium" --version

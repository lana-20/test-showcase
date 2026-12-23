#!/usr/bin/env bash
# Install Mobium (linux/amd64).
#   default             the pinned release, verified against SHA256SUMS
#   MOBIUM_REF=<ref>    a build of mobiumdev/mobium at that branch or tag, for
#                       errors only unreleased code reports; needs Go
set -euo pipefail
VERSION="${MOBIUM_VERSION:-v0.1.0-rc1}"
V="${VERSION#v}"
DEST="${MOBIUM_INSTALL_DIR:-$HOME/.local/bin}"
TMP="$(mktemp -d)"
mkdir -p "$DEST"
if [ -n "${MOBIUM_REF:-}" ]; then
  git clone -q --depth 1 --branch "$MOBIUM_REF" https://github.com/mobiumdev/mobium.git "$TMP/src"
  SHA="$(git -C "$TMP/src" rev-parse --short HEAD)"
  (cd "$TMP/src" && CGO_ENABLED=0 go build -trimpath \
    -ldflags "-s -w -X main.version=$MOBIUM_REF@$SHA" -o "$DEST/mobium" ./cmd/mobium)
else
  ASSET="mobium_${V}_linux_amd64.tar.gz"
  BASE="https://github.com/mobiumdev/mobium/releases/download/$VERSION"
  # GitHub release downloads fail now and then: retry them (infra only).
  curl -fsSL --retry 4 --retry-delay 5 --retry-all-errors -o "$TMP/$ASSET" "$BASE/$ASSET"
  curl -fsSL --retry 4 --retry-delay 5 --retry-all-errors -o "$TMP/SHA256SUMS" "$BASE/SHA256SUMS"
  (cd "$TMP" && grep " $ASSET\$" SHA256SUMS | sha256sum -c -)
  tar -xzf "$TMP/$ASSET" -C "$TMP"
  install -m 0755 "$(find "$TMP" -type f -name mobium | head -1)" "$DEST/mobium"
fi
echo "$DEST" >> "${GITHUB_PATH:-/dev/null}"
"$DEST/mobium" --version

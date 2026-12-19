#!/usr/bin/env bash
# The vibium CLI, driven by test code with no model, against the web store,
# as shipped and with planted bugs; plus the control tests.
BROWSER_CLI=vibium
BROWSER_CLI_SUITE=vibium-cli
export DEMO_PORT="${DEMO_PORT:-4181}"   # its own port, so the two suites never share a server
source "$(dirname "$0")/lib/browser-cli.sh"

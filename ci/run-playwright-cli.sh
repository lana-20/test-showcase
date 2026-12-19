#!/usr/bin/env bash
# playwright-cli, driven by test code with no model, against the web store,
# as shipped and with planted bugs; plus the control tests.
BROWSER_CLI=playwright-cli
BROWSER_CLI_SUITE=playwright-cli
source "$(dirname "$0")/lib/browser-cli.sh"

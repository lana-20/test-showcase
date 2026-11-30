#!/usr/bin/env bash
# Claude Code agents on top of the Playwright suite: a tester driving
# playwright-cli and the vibium CLI, and Playwright's own generator and healer
# agents (init-agents --loop claude). Each verdict is checked by something
# that does not trust the agent: planted bugs, the real runner, a diff.
#
# Auth is the Claude subscription, never an API key: the CLI's own login on a
# workstation, CLAUDE_CODE_OAUTH_TOKEN (from `claude setup-token`) in CI.
SUITE=playwright-agentic
source "$(dirname "$0")/lib/common.sh"
command -v claude >/dev/null || { echo "claude (Claude Code CLI) is not on PATH" >&2; finish 2; }
unset ANTHROPIC_API_KEY VIBIUM_BIN_PATH
(cd "$REPO/suites/playwright" && { [ -d node_modules ] || npm ci --no-audit --no-fund; })
cd "$SUITE_DIR"
[ -d node_modules ] || npm ci --no-audit --no-fund
log "Running the agentic suite (agent model: ${AGENT_MODEL:-sonnet}, ${AGENT_WORKERS:-2} in parallel)"
set +e
ALLURE_RESULTS_DIR="$RESULTS" npx playwright test
code=$?
set -e
finish $code

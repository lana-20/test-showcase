import { defineConfig } from "@playwright/test";
import { ORIGIN, PORT, ensureTokens } from "./lib/variants";

// This config runs the harness, not a browser: every test starts a Claude
// Code agent, then checks what it did with something that does not trust it
// (the real test runner, a diff, a planted bug).
ensureTokens();

export default defineConfig({
  testDir: "./tests",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: 0, // an agent that is right two times in three should show as flaky
  workers: Number(process.env.AGENT_WORKERS ?? 2),
  timeout: 10 * 60_000,
  reporter: [
    ["list"],
    ["allure-playwright", {
      resultsDir: process.env.ALLURE_RESULTS_DIR ?? "allure-results",
      detail: true,
      suiteTitle: false,
      environmentInfo: {
        Suite: "Playwright · agentic",
        Agent: `Claude Code (claude -p), model ${process.env.AGENT_MODEL ?? "sonnet"}`,
        Auth: "Claude subscription (no API key)",
        Node: process.version,
      },
    }],
  ],
  webServer: {
    command: `node ../../demo-app/serve.mjs ${PORT}`,
    url: `${ORIGIN}/index.html`,
    reuseExistingServer: false, // the server must know this run's variant tokens
    env: { TIDEPOOL_VARIANTS: process.env.TIDEPOOL_VARIANTS! },
    stdout: "ignore",
    stderr: "pipe",
  },
});

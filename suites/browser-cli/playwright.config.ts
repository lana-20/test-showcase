import { defineConfig } from "@playwright/test";
import type { DriverId } from "./lib/session";
import { ORIGIN, PORT } from "./lib/store";

// The purchase, made through a browser CLI in a session of the test's own.
// BROWSER_CLI names the CLI: playwright-cli or vibium.
const driver = process.env.BROWSER_CLI;
if (driver !== "playwright-cli" && driver !== "vibium") throw new Error(`BROWSER_CLI must be playwright-cli or vibium, not ${driver}`);

export default defineConfig<{ driver: DriverId }>({
  testDir: "./tests",
  forbidOnly: !!process.env.CI,
  retries: 0, // a flaky test should show up as flaky
  timeout: 2 * 60_000,
  use: { driver },
  reporter: [
    ["list"],
    ["allure-playwright", {
      resultsDir: process.env.ALLURE_RESULTS_DIR ?? "allure-results",
      detail: true,
      suiteTitle: false,
      environmentInfo: { Suite: `${driver} CLI`, Driver: driver, Node: process.version },
    }],
  ],
  webServer: {
    command: `node ../../demo-app/serve.mjs ${PORT}`,
    url: `${ORIGIN}/index.html`,
    reuseExistingServer: !process.env.CI,
    stdout: "ignore",
    stderr: "pipe",
  },
});

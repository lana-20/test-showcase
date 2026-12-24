import { defineConfig } from "@playwright/test";
import type { DriverId } from "./lib/session";
import { ORIGIN, PORT } from "./lib/store";

// The six tests every UI suite runs, through a browser CLI, each in a session of its own.
// BROWSER_CLI names the CLI: playwright-cli or vibium.
const driver = process.env.BROWSER_CLI;
if (driver !== "playwright-cli" && driver !== "vibium") throw new Error(`BROWSER_CLI must be playwright-cli or vibium, not ${driver}`);

export default defineConfig<{ driver: DriverId }>({
  testDir: "./tests",
  forbidOnly: !!process.env.CI,
  retries: 0, // a flaky test should show up as flaky
  timeout: 3 * 60_000,
  workers: 1, // the purchase's time is compared, so nothing runs beside it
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

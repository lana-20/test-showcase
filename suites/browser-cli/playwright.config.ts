import { defineConfig } from "@playwright/test";
import { ORIGIN, PORT } from "./lib/store";

// Tests drive a browser through a CLI (playwright-cli, the vibium CLI), each
// in its own session, against the Morpho Market store, as shipped and with
// planted bugs. The control tests run the scripted Playwright suite against the
// same bugs.
// BROWSER_CLI=playwright-cli or vibium runs one CLI's tests (plus the
// controls); unset, both.

export default defineConfig({
  testDir: "./tests",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: 0, // a flaky test should show up as flaky
  workers: process.env.CI ? 2 : 4,
  timeout: 2 * 60_000,
  reporter: [
    ["list"],
    ["allure-playwright", {
      resultsDir: process.env.ALLURE_RESULTS_DIR ?? "allure-results",
      detail: true,
      suiteTitle: false,
      environmentInfo: {
        Suite: process.env.BROWSER_CLI ? `${process.env.BROWSER_CLI} CLI` : "Browser CLIs",
        Drivers: process.env.BROWSER_CLI ?? "playwright-cli, vibium CLI",
        Node: process.version,
      },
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

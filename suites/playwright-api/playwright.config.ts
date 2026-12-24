import { defineConfig } from "@playwright/test";

// DEMO_URL points at an already running demo app. Without it, Playwright starts
// ../../demo-app itself on DEMO_PORT. No browser is involved.
const PORT = Number(process.env.DEMO_PORT ?? 4174);
const DEMO_URL = process.env.DEMO_URL;
const baseURL = (DEMO_URL ?? `http://127.0.0.1:${PORT}`).replace(/\/?$/, "/");

export default defineConfig({
  testDir: "./tests",
  fullyParallel: true, // every test has a customer of its own
  forbidOnly: !!process.env.CI,
  retries: 0, // a flaky test should show up as flaky, not be hidden by retries
  reporter: [
    ["list"],
    ["allure-playwright", {
      resultsDir: process.env.ALLURE_RESULTS_DIR ?? "allure-results",
      detail: true,
      suiteTitle: false,
      environmentInfo: { Suite: "Playwright API", Node: process.version, Target: `${baseURL}api/` },
    }],
  ],
  use: { baseURL, trace: "retain-on-failure" },
  webServer: DEMO_URL ? undefined : {
    command: `node ../../demo-app/serve.mjs ${PORT}`,
    url: `${baseURL}api/products`,
    // Never test a server left over from another run: it may carry other bugs.
    reuseExistingServer: false,
    stdout: "ignore",
    stderr: "pipe",
  },
});

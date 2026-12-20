import { resolve } from "node:path";
import { defineConfig } from "mobilewright";

// One emulator runs one app in front, so the tests take turns (one worker).
// Each test still gets a Mobilewright connection of its own: the device
// fixture connects before the test and disconnects after it.
export default defineConfig({
  testDir: "./tests",
  platform: "android",
  bundleId: "dev.mobium.shop",
  autoAppLaunch: false, // the catalog fixture clears the store's data, then launches it
  // As `mobilewright devices` lists it: the AVD's name, or the address over TCP.
  deviceId: process.env.DEVICE_NAME,
  // Installed once per run.
  installApps: resolve(process.env.APP_PATH ?? "../../apps/MorphoMarket-android.apk"),
  timeout: 3 * 60_000,
  expect: { timeout: 10_000 },
  retries: 0, // a flaky test should show up as flaky
  workers: 1,
  forbidOnly: !!process.env.CI,
  reporter: [
    ["list"],
    ["allure-playwright", {
      resultsDir: process.env.ALLURE_RESULTS_DIR ?? "allure-results",
      detail: true,
      suiteTitle: false,
      environmentInfo: { Suite: "Mobilewright", Node: process.version },
    }],
  ],
});

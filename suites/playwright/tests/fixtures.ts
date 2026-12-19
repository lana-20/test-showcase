import { test as base, chromium, expect, type Browser } from "@playwright/test";
import { CatalogPage } from "../pages/store";

type Pages = { store: CatalogPage };

// With KERNEL_CDP_URL set (ci/run-playwright-kernel.sh), tests run in a Kernel
// cloud browser over CDP instead of a local Chromium. Each test still gets a
// fresh context. The session itself is deleted by the script, not here.
const kernelCdpUrl = process.env.KERNEL_CDP_URL;

export const test = base.extend<Pages, { browser: Browser }>({
  ...(kernelCdpUrl
    ? {
        browser: [
          async ({}, use) => {
            const browser = await chromium.connectOverCDP(kernelCdpUrl, { timeout: 30_000 });
            await use(browser);
            await browser.close(); // disconnects; the cloud session is deleted by the run script
          },
          { scope: "worker" },
        ],
      }
    : {}),
  /** Morpho Market's pages, before the store is opened. Each test gets a fresh
   *  browser context, so it finds an empty cart. */
  store: async ({ page }, use) => use(new CatalogPage(page)),
});

export { expect };

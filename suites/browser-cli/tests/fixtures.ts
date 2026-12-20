// browserSession gives the test a clear start and quit: a CLI browser session
// of its own, started before the test and quit after it, then checked that
// nothing of it is still running. `store` is the store's catalog, not yet opened.
import { test as base } from "@playwright/test";
import { attachment } from "allure-js-commons";
import { BrowserSession, sessionFor, type DriverId } from "../lib/session";
import { STORE_URL } from "../lib/store";
import { CatalogPage } from "../pages/store";

type Options = { driver: DriverId };
type Fixtures = { browserSession: BrowserSession; store: CatalogPage };

export const test = base.extend<Options & Fixtures>({
  driver: ["playwright-cli", { option: true }],

  browserSession: async ({ driver }, use, testInfo) => {
    const session = sessionFor(driver, BrowserSession.nameFor(testInfo.testId), testInfo.outputPath("cli"));
    await session.start(STORE_URL);
    try {
      await use(session);
    } finally {
      await session.quit();
      const log = session.log();
      if (log && testInfo.status !== testInfo.expectedStatus) await attachment(log.name, log.text, "text/plain");
    }
  },

  store: async ({ browserSession }, use) => use(new CatalogPage(browserSession)),
});

// Fixtures give every test a clear start and quit, so tests are atomic and
// run in parallel in any order. browserSession is a CLI browser session of the
// test's own, started on its variant of the app before the test and quit
// after it, then checked that nothing of it is still running.
import { test as base } from "@playwright/test";
import { attachment } from "allure-js-commons";
import { BrowserSession, sessionFor, type DriverId } from "../lib/session";
import { variantUrl, type Variant } from "../lib/variants";

type Options = { driver: DriverId; variant: Variant };
type Fixtures = { browserSession: BrowserSession };

export const test = base.extend<Options & Fixtures>({
  driver: ["playwright-cli", { option: true }],
  variant: ["clean", { option: true }],

  browserSession: async ({ driver, variant }, use, testInfo) => {
    const session = sessionFor(driver, BrowserSession.nameFor(testInfo.testId), testInfo.outputPath("cli"));
    await session.start(variantUrl(variant));
    try {
      await use(session);
    } finally {
      await session.quit();
      const log = session.log();
      if (log && testInfo.status !== testInfo.expectedStatus) await attachment(log.name, log.text, "text/plain");
    }
  },
});

export { expect } from "@playwright/test";

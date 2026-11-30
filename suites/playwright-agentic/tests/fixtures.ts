// Fixtures give every test a clear start and quit, so tests are atomic and
// can run in parallel in any order:
//
//   browserSession  a CLI browser session of its own, started at its variant
//                   of the app before the test, quit after it, then checked
//                   that nothing of it is still running.
//   workspace       a private copy of the scripted suite with Playwright's
//                   agents set up, removed after a passing test (kept on
//                   failure as evidence).
//
// The Claude Code session itself starts and quits inside runAgent().
import { rmSync } from "node:fs";
import { test as base } from "@playwright/test";
import { step } from "allure-js-commons";
import { BrowserSession, sessionFor, type DriverId } from "../lib/session";
import { variantUrl, type Variant } from "../lib/variants";
import { makeWorkspace, type Workspace } from "../lib/workspace";

type Options = {
  driver: DriverId;
  variant: Variant;
  /** Scripted specs (from suites/playwright/tests) to copy into the workspace. */
  workspaceSpecs: string[];
};

type Fixtures = {
  browserSession: BrowserSession;
  workspace: Workspace;
};

export const test = base.extend<Options & Fixtures>({
  driver: ["playwright-cli", { option: true }],
  variant: ["clean", { option: true }],
  workspaceSpecs: [[], { option: true }],

  browserSession: async ({ driver, variant }, use, testInfo) => {
    const session = sessionFor(driver, BrowserSession.nameFor(testInfo.testId), testInfo.outputPath("agent"));
    await session.start(variantUrl(variant));
    try {
      await use(session);
    } finally {
      await session.quit();
    }
  },

  workspace: async ({ workspaceSpecs }, use, testInfo) => {
    const ws = await makeWorkspace(testInfo.outputPath("ws"), workspaceSpecs);
    await use(ws);
    await step("Remove the workspace", async () => {
      // On failure, keep it: the generated or healed code is the evidence.
      if (testInfo.status === testInfo.expectedStatus) rmSync(ws.dir, { recursive: true, force: true });
    });
  },
});

export { expect } from "@playwright/test";

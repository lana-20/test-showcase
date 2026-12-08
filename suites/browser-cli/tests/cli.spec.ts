// The same three scenarios through two browser CLIs, playwright-cli and the
// vibium CLI, the way a coding agent would drive them, but run by the test
// code itself: no model involved. Each CLI is its own suite: BROWSER_CLI
// names the one to run (ci/run-playwright-cli.sh, ci/run-vibium-cli.sh).
//
// Every scenario runs twice. On the app as shipped it must pass. On a variant
// with a planted bug it must fail, at the check that bug breaks, so each check
// is shown to be able to fail.
//
// Atomic: the browserSession fixture starts this test's own CLI session before
// the test and quits it after; tests run in parallel.
import { epic, feature, parameter, story } from "allure-js-commons";
import type { BrowserSession, DriverId } from "../lib/session";
import { variantUrl, type Variant } from "../lib/variants";
import { BoardPage, CatalogPage, DEMO_USER, LoginPage } from "../pages/tidepool";
import { expect, test } from "./fixtures";

type Scenario = {
  id: string;
  feature: string;
  bug: Variant;
  /** The check the planted bug must break. */
  caughtBy: RegExp;
  run(login: LoginPage, base: string, cli: BrowserSession): Promise<void>;
};

const SCENARIOS: Scenario[] = [
  {
    id: "reserving devices confirms the right count",
    feature: "Catalog",
    bug: "confirm-count",
    caughtBy: /Confirmation/,
    async run(login, base, cli) {
      await (await login.open("index.html?next=catalog.html")).signInAs(DEMO_USER.username, DEMO_USER.password);
      const catalog = await new CatalogPage(cli, base).waitLoaded();
      await catalog.addToCart("Pixel 8", "iPhone 16");
      await catalog.expectCartCount("2");
      await catalog.reserveDevices();
      await catalog.expectConfirmation("Reserved 2 devices.");
      await catalog.expectCartCount("0");
    },
  },
  {
    id: "searching the catalog ignores case",
    feature: "Catalog",
    bug: "search-case",
    caughtBy: /Status line|Results/,
    async run(login, base, cli) {
      await (await login.open("index.html?next=catalog.html")).signInAs(DEMO_USER.username, DEMO_USER.password);
      const catalog = await new CatalogPage(cli, base).waitLoaded();
      await catalog.searchFor("pixel");
      await catalog.expectStatus("2 devices");
      await catalog.expectResults(["Pixel 8 · Android 15", "Pixel 7 emulator · Android 14"]);
    },
  },
  {
    id: "a duplicate task that differs only in case is refused",
    feature: "Tasks",
    bug: "duplicate-task",
    caughtBy: /Task error|Task count/,
    async run(login, base, cli) {
      await (await login.open()).signInAs(DEMO_USER.username, DEMO_USER.password);
      const board = await new BoardPage(cli, base).waitLoaded();
      await board.add("Root-cause the timeout", "root-cause the TIMEOUT");
      await board.expectError("That task is already on the list.");
      await board.expectTaskCount(1);
    },
  },
];

const ALL_DRIVERS: DriverId[] = ["playwright-cli", "vibium"];
const only = process.env.BROWSER_CLI as DriverId | undefined;
if (only && !ALL_DRIVERS.includes(only)) throw new Error(`BROWSER_CLI must be one of ${ALL_DRIVERS.join(", ")}, not ${only}`);
const DRIVERS = only ? [only] : ALL_DRIVERS;

for (const driver of DRIVERS) {
  for (const s of SCENARIOS) {
    for (const variant of ["clean", s.bug] as const) {
      test.describe(() => {
        test.use({ driver, variant });

        const title = variant === "clean" ? "passes on the app as shipped" : `fails on the planted bug (${s.bug})`;
        test(`${driver} · ${s.id} · ${title}`, async ({ browserSession }) => {
          await epic(`${driver} CLI, no model`);
          await feature(`${s.feature} · ${driver}`);
          await story(s.id);
          await parameter("driver", driver);
          await parameter("variant", variant);
          const base = variantUrl(variant);
          const login = new LoginPage(browserSession, base);
          if (variant === "clean") {
            await s.run(login, base, browserSession);
          } else {
            const error = await s.run(login, base, browserSession).then(() => null, (e: Error) => e);
            expect(error, "the planted bug went unnoticed").not.toBeNull();
            expect(error!.message, "it failed at the check the bug breaks").toMatch(s.caughtBy);
          }
        });
      });
    }
  }
}

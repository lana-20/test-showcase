// Controls for the planted bugs themselves. The scripted Playwright suite
// (suites/playwright) runs against the store as shipped and with each bug on.
// As shipped, everything must pass; each bug must break exactly the tests it is
// meant to break. A planted bug that breaks nothing would let a check that can
// never fail look right.
// The controls run in parallel and share nothing: each has its own output
// folder, and every scripted test gets a fresh browser context.
import { execFileSync } from "node:child_process";
import { join } from "node:path";
import { test, expect } from "@playwright/test";
import { attachment, epic, feature, parameter } from "allure-js-commons";
import { BUGS, ORIGIN, type Bug } from "../lib/store";
import { PURCHASE } from "../pages/store";

const SCRIPTED = join(__dirname, "..", "..", "playwright");

const MUST_FAIL: Record<Bug | "as shipped", string[]> = {
  "as shipped": [],
  "tax-before-discount": [PURCHASE.test],
  "expired-accepted": ["a refused code says why and takes nothing off"],
  "stale-badge": [PURCHASE.test, "removing the last item asks first"], // the purchase empties the cart too
  "declined-succeeds": ["a declined card places no order"],
};

function outcomes(report: any): Map<string, string> {
  const out = new Map<string, string>();
  const walk = (suite: any) => {
    for (const s of suite.suites ?? []) walk(s);
    for (const spec of suite.specs ?? []) {
      const results = spec.tests.flatMap((t: any) => t.results);
      out.set(spec.title, results.every((r: any) => r.status === "passed") ? "passed" : "failed");
    }
  };
  for (const s of report.suites) walk(s);
  return out;
}

for (const variant of ["as shipped", ...BUGS] as const) {
  test(`scripted suite on the store ${variant === "as shipped" ? variant : `with ${variant}`} fails exactly ${MUST_FAIL[variant].length ? MUST_FAIL[variant].map((t) => `"${t}"`).join(", ") : "nothing"}`, async ({}, testInfo) => {
    await epic("Controls");
    await feature("Planted bugs, checked by the scripted suite");
    await parameter("bug", variant);
    let json: string;
    try {
      json = execFileSync("npx", ["playwright", "test", "--reporter=json", "--workers=2",
        // Atomic: each control owns its output folder. A shared test-results/
        // is cleared by every run at start, deleting the traces of runs in flight.
        `--output=${testInfo.outputPath("scripted")}`], {
        cwd: SCRIPTED, env: { ...process.env, DEMO_URL: ORIGIN, SHOP_BUGS: variant === "as shipped" ? "" : variant, CI: "" }, encoding: "utf8", maxBuffer: 64 << 20,
      });
    } catch (e: any) {
      json = e.stdout; // a failing run exits 1; the report is still on stdout
    }
    const got = outcomes(JSON.parse(json));
    await attachment("scripted outcomes", JSON.stringify(Object.fromEntries(got), null, 2), "application/json");
    expect(got.size, "the scripted suite ran").toBeGreaterThan(5);
    const failed = [...got].filter(([, s]) => s !== "passed").map(([t]) => t).sort();
    expect(failed).toEqual([...MUST_FAIL[variant]].sort());
  });
}

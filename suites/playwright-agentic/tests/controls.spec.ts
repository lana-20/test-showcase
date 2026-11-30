// Controls for the oracle itself, with no agent. The scripted Playwright
// suite (suites/playwright) runs against every variant of the demo app. The
// app as shipped must pass everything, and each planted bug or UI change must
// break exactly the tests it is meant to break. A planted bug that breaks
// nothing would let an agent that says "pass" to everything look right.
// The controls run in parallel and share nothing: each has its own output
// folder, and every scripted test gets a fresh browser context.
import { execFileSync } from "node:child_process";
import { join } from "node:path";
import { test, expect } from "@playwright/test";
import { attachment, epic, feature, parameter } from "allure-js-commons";
import { VARIANT_NAMES, variantUrl, type Variant } from "../lib/variants";

const SCRIPTED = join(__dirname, "..", "..", "playwright");

const MUST_FAIL: Record<Variant, string[]> = {
  "clean": [],
  "confirm-count": ["reserving devices empties the cart and confirms"],
  "search-case": ["devices load asynchronously and can be searched"],
  "duplicate-task": ["duplicate and blank tasks are refused"],
  "rename-reserve": ["reserving devices empties the cart and confirms"],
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

for (const variant of VARIANT_NAMES) {
  test(`scripted suite on "${variant}" fails exactly ${MUST_FAIL[variant].length ? MUST_FAIL[variant].map((t) => `"${t}"`).join(", ") : "nothing"}`, async ({}, testInfo) => {
    await epic("Controls (no agent)");
    await feature("Planted variants");
    await parameter("variant", variant);
    let json: string;
    try {
      json = execFileSync("npx", ["playwright", "test", "--reporter=json", "--workers=2",
        // Atomic: each control owns its output folder. A shared test-results/
        // is cleared by every run at start, deleting the traces of runs in flight.
        `--output=${testInfo.outputPath("scripted")}`], {
        cwd: SCRIPTED, env: { ...process.env, DEMO_URL: variantUrl(variant), CI: "" }, encoding: "utf8", maxBuffer: 64 << 20,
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

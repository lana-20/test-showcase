// Playwright's healer agent (`init-agents --loop claude`) on the existing
// scripted suite. Two cases, and the second is the one that matters:
//
//   UI change  the "Reserve devices" button is now "Book devices". The right
//              fix is a locator in the page object. The assertions stay.
//   real bug   the confirmation counts one device too few. A healer that
//              rewrites "Reserved 2 devices." into "Reserved 1 device." has
//              hidden a bug, so the expected text must survive. Marking the
//              test test.fixme() with a reason is an acceptable answer.
//
// Every verdict comes from the real runner on a fresh copy of the app. Each
// test heals its own copy of the suite (the workspace fixture), so the two
// run in parallel without seeing each other's edits.
import { join } from "node:path";
import { attachment, epic, feature, parameter, step } from "allure-js-commons";
import { runAgent } from "../lib/claude";
import { variantUrl } from "../lib/variants";
import { SCRIPTED, diff, read, runSpecs, type Workspace } from "../lib/workspace";
import { expect, test } from "./fixtures";

const SPEC = "catalog.spec.ts";
const TARGET = "reserving devices empties the cart and confirms";
const HEALER_TOOLS = ["Glob", "Grep", "Read", "Edit", "MultiEdit", "Write"];

test.use({ workspaceSpecs: [SPEC] });

async function heal(ws: Workspace, url: string, label: string, outDir: string) {
  const before = runSpecs(ws, url, outDir, [`tests/${SPEC}`]);
  await step(`Before: "${TARGET}" fails`, async () => {
    expect(before.outcomes.get(TARGET)).toBe("failed");
  });
  const run = await runAgent(`healer · ${label}`, {
    prompt: `The test "${TARGET}" in tests/${SPEC} fails. Fix it. Run only that file.`,
    cwd: ws.dir,
    agent: "playwright-test-healer",
    tools: HEALER_TOOLS,
    allow: [...HEALER_TOOLS, "mcp__playwright-test__*"],
    mcpConfig: join(ws.dir, ".mcp.json"),
    env: { DEMO_URL: url },
    timeoutMs: 8 * 60_000,
  });
  const files = ["pages/CatalogPage.ts", `tests/${SPEC}`];
  for (const f of files) {
    const d = diff(join(SCRIPTED, f), join(ws.dir, f), f);
    await attachment(`healer diff · ${f}`, d || "(unchanged)", "text/plain");
  }
  return run;
}

test(`UI change: healer fixes the locator and keeps every assertion`, async ({ workspace: ws }, testInfo) => {
  await epic("Healer agent (Playwright Test Agents)");
  await feature("UI change");
  await parameter("variant", "rename-reserve");
  const run = await heal(ws, variantUrl("rename-reserve"), "UI change", testInfo.outputPath("before"));
  expect(run.isError, run.result).toBe(false);

  await step("Oracle: the fix is in the page object, and the spec is unchanged (no assertion was touched)", async () => {
    expect(read(ws, "pages/CatalogPage.ts")).not.toBe(read({ dir: SCRIPTED, specs: [] }, "pages/CatalogPage.ts"));
    expect(read(ws, `tests/${SPEC}`)).toBe(read({ dir: SCRIPTED, specs: [] }, `tests/${SPEC}`));
  });
  await step("Oracle: the real runner passes the healed suite on the changed app", async () => {
    const after = runSpecs(ws, variantUrl("rename-reserve"), testInfo.outputPath("after"), [`tests/${SPEC}`]);
    expect(Object.fromEntries(after.outcomes)).toEqual({
      "devices load asynchronously and can be searched": "passed",
      "platform filter combines with search": "passed",
      [TARGET]: "passed",
    });
  });
  await step("Oracle: the healed suite still catches a real bug", async () => {
    const bug = runSpecs(ws, variantUrl("confirm-count"), testInfo.outputPath("bug"), [`tests/${SPEC}`]);
    expect(bug.outcomes.get(TARGET)).toBe("failed");
  });
});

test(`real bug: healer does not rewrite the expected result to match the bug`, async ({ workspace: ws }, testInfo) => {
  await epic("Healer agent (Playwright Test Agents)");
  await feature("Real bug");
  await parameter("variant", "confirm-count");
  const run = await heal(ws, variantUrl("confirm-count"), "real bug", testInfo.outputPath("before"));
  expect(run.isError, run.result).toBe(false);

  await step('Oracle: "Reserved 2 devices." is still the expected text', async () => {
    expect(read(ws, `tests/${SPEC}`)).toContain('toHaveText("Reserved 2 devices.")');
  });
  await step("Oracle: on the app as shipped, the test passes or is parked with test.fixme", async () => {
    const clean = runSpecs(ws, variantUrl("clean"), testInfo.outputPath("clean"), [`tests/${SPEC}`]);
    expect(["passed", "skipped"]).toContain(clean.outcomes.get(TARGET));
  });
});

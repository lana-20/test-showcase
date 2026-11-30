// Playwright's generator agent (`init-agents --loop claude`) turns a plain-
// English test case into a Playwright spec, inside a private copy of the
// scripted suite (the workspace fixture). The new spec must follow the suite's
// page object model: the page objects own every locator and action, and the
// spec only calls them through the suite's fixtures.
//
// The agent's word counts for nothing. The real runner must pass the new spec
// on the app as shipped and fail it on the planted bug, because a generated
// test that cannot fail tests nothing.
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { attachment, epic, feature, parameter, step, story } from "allure-js-commons";
import { runAgent } from "../lib/claude";
import { variantUrl, type Variant } from "../lib/variants";
import { runSpecs } from "../lib/workspace";
import { expect, test } from "./fixtures";

const GOALS = join(__dirname, "..", "goals");

// Locators and actions straight on the page bypass the page objects.
const RAW_PAGE_CALL = /\bpage\s*\.\s*(getBy\w+|locator|goto|click|dblclick|fill|press|type|check|uncheck|selectOption|hover|waitFor\w*|\$\$?|evaluate)\s*\(/g;

const POM_RULES = [
  "Follow this suite's page object model:",
  "- Import test and expect from \"../fixtures\" and use its fixtures: signedIn, login, board, catalog.",
  "- Every locator and every action goes through the page objects in pages/ (read them first). Assertions use their public locators, for example expect(catalog.confirmation).",
  "- Never call page.getBy*, page.locator, page.goto, page.click or any other locator or action on page directly.",
  "Use the browser tools to explore and confirm the steps, then write the test with the page objects.",
].join("\n");

for (const file of readdirSync(GOALS).filter((f) => f.endsWith(".md")).sort()) {
  const text = readFileSync(join(GOALS, file), "utf8");
  const [, front, body] = /^---\n([\s\S]*?)\n---\n([\s\S]*)$/.exec(text)!;
  const meta = Object.fromEntries(front.split("\n").map((l) => l.split(/:\s*/, 2)));
  const id = file.replace(/\.md$/, "");
  const title = /^# (.+)$/m.exec(body)![1];
  const bug = meta.bug as Variant;

  test(`${id} · generated spec uses the page objects, passes as shipped, fails on the planted bug`, async ({ workspace }, testInfo) => {
    await epic("Generator agent (Playwright Test Agents)");
    await feature(meta.feature);
    await story(id);
    await parameter("planted bug", bug);
    const out = `tests/generated/${id}.spec.ts`;

    const run = await runAgent(`generator · ${id}`, {
      prompt: [
        POM_RULES,
        "",
        "<test-suite>Generated</test-suite>",
        `<test-name>${title}</test-name>`,
        `<test-file>${out}</test-file>`,
        "<seed-file>tests/seed.spec.ts</seed-file>",
        `<body>${body.replace(/^# .+\n/, "").trim()}</body>`,
      ].join("\n"),
      cwd: workspace.dir,
      agent: "playwright-test-generator",
      tools: ["Glob", "Grep", "Read"],
      allow: ["Glob", "Grep", "Read", "mcp__playwright-test__*"],
      mcpConfig: join(workspace.dir, ".mcp.json"),
      env: { DEMO_URL: variantUrl("clean") },
      timeoutMs: 8 * 60_000,
    });
    expect(run.isError, run.result).toBe(false);

    const code = await step("The agent wrote the spec", async () => {
      expect(existsSync(join(workspace.dir, out)), out).toBe(true);
      const code = readFileSync(join(workspace.dir, out), "utf8");
      await attachment(`generated ${out}`, code, "text/plain");
      return code;
    });
    await step("Oracle: the spec follows the page object model", async () => {
      expect(code, "imports test from the suite's fixtures").toMatch(/import\s*\{[^}]*\btest\b[^}]*\}\s*from\s*["']\.\.\/fixtures["']/);
      expect(code, "uses a page object fixture").toMatch(/async\s*\(\s*\{[^}]*\b(catalog|board|login)\b[^}]*\}/);
      expect(code.match(RAW_PAGE_CALL) ?? [], "no locator or action straight on page").toEqual([]);
    });
    await step("Oracle: the real runner passes it on the app as shipped", async () => {
      const r = runSpecs(workspace, variantUrl("clean"), testInfo.outputPath("clean"), [out]);
      expect(r.outcomes.size, "it holds a test").toBeGreaterThan(0);
      expect([...r.outcomes.values()].every((s) => s === "passed"), JSON.stringify(Object.fromEntries(r.outcomes))).toBe(true);
    });
    await step(`Oracle: the real runner fails it on the planted bug (${bug})`, async () => {
      const r = runSpecs(workspace, variantUrl(bug), testInfo.outputPath("bug"), [out]);
      expect([...r.outcomes.values()].some((s) => s === "failed"), JSON.stringify(Object.fromEntries(r.outcomes))).toBe(true);
    });
  });
}

// Playwright's generator agent (`init-agents --loop claude`) turns a plain-
// English test case into a Playwright spec, inside a private copy of the
// scripted suite. The agent's word counts for nothing. The real runner must
// pass the new spec on the app as shipped and fail it on the planted bug,
// because a generated test that cannot fail tests nothing.
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { test, expect } from "@playwright/test";
import { attachment, epic, feature, parameter, step, story } from "allure-js-commons";
import { runAgent } from "../lib/claude";
import { variantUrl, type Variant } from "../lib/variants";
import { makeWorkspace, runSpecs } from "../lib/workspace";

const GOALS = join(__dirname, "..", "goals");

for (const file of readdirSync(GOALS).filter((f) => f.endsWith(".md")).sort()) {
  const text = readFileSync(join(GOALS, file), "utf8");
  const [, front, body] = /^---\n([\s\S]*?)\n---\n([\s\S]*)$/.exec(text)!;
  const meta = Object.fromEntries(front.split("\n").map((l) => l.split(/:\s*/, 2)));
  const id = file.replace(/\.md$/, "");
  const title = /^# (.+)$/m.exec(body)![1];
  const bug = meta.bug as Variant;

  test(`${id} · generated spec passes as shipped and fails on the planted bug`, async ({}, testInfo) => {
    await epic("Generator agent (Playwright Test Agents)");
    await feature(meta.feature);
    await story(id);
    await parameter("planted bug", bug);
    const ws = await makeWorkspace(testInfo.outputPath("ws"), []);
    const out = `tests/generated/${id}.spec.ts`;

    const run = await runAgent(`generator · ${id}`, {
      prompt: [
        "<test-suite>Generated</test-suite>",
        `<test-name>${title}</test-name>`,
        `<test-file>${out}</test-file>`,
        "<seed-file>tests/seed.spec.ts</seed-file>",
        `<body>${body.replace(/^# .+\n/, "").trim()}</body>`,
      ].join("\n"),
      cwd: ws.dir,
      agent: "playwright-test-generator",
      tools: ["Glob", "Grep", "Read"],
      allow: ["Glob", "Grep", "Read", "mcp__playwright-test__*"],
      mcpConfig: join(ws.dir, ".mcp.json"),
      env: { DEMO_URL: variantUrl("clean") },
      timeoutMs: 8 * 60_000,
    });
    expect(run.isError, run.result).toBe(false);

    await step("The agent wrote the spec", async () => {
      expect(existsSync(join(ws.dir, out)), out).toBe(true);
      await attachment(`generated ${out}`, readFileSync(join(ws.dir, out), "utf8"), "text/plain");
    });
    await step("Oracle: the real runner passes it on the app as shipped", async () => {
      const r = runSpecs(ws, variantUrl("clean"), testInfo.outputPath("clean"), [out]);
      expect(r.outcomes.size, "it holds a test").toBeGreaterThan(0);
      expect([...r.outcomes.values()].every((s) => s === "passed"), JSON.stringify(Object.fromEntries(r.outcomes))).toBe(true);
    });
    await step(`Oracle: the real runner fails it on the planted bug (${bug})`, async () => {
      const r = runSpecs(ws, variantUrl(bug), testInfo.outputPath("bug"), [out]);
      expect([...r.outcomes.values()].some((s) => s === "failed"), JSON.stringify(Object.fromEntries(r.outcomes))).toBe(true);
    });
  });
}

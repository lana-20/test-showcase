// A private copy of the scripted Playwright suite for one test, turned
// agentic with Playwright's own `init-agents --loop claude` (planner,
// generator and healer agents plus the test MCP server).
//
// Atomic: every test gets its own copy, its own output folders and its own
// target URL, so agents editing files in parallel never see each other.
import { execFileSync, spawnSync } from "node:child_process";
import { cpSync, mkdirSync, readFileSync, rmSync, symlinkSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { attachment, step } from "allure-js-commons";

export const SCRIPTED = join(__dirname, "..", "..", "playwright");

export type Workspace = { dir: string; specs: string[] };

export async function makeWorkspace(dir: string, specs: string[]): Promise<Workspace> {
  return step("Copy the scripted suite and run `playwright init-agents --loop claude`", async () => {
    rmSync(dir, { recursive: true, force: true });
    mkdirSync(join(dir, "tests"), { recursive: true });
    for (const f of ["package.json", "playwright.config.ts", "pages"]) cpSync(join(SCRIPTED, f), join(dir, f), { recursive: true });
    for (const f of ["fixtures.ts", ...specs]) cpSync(join(SCRIPTED, "tests", f), join(dir, "tests", f));
    symlinkSync(join(SCRIPTED, "node_modules"), join(dir, "node_modules"));
    const out = execFileSync("npx", ["playwright", "init-agents", "--loop", "claude"], { cwd: dir, encoding: "utf8" });
    // The seed test is what the agents' browser starts from: a signed-in page,
    // through the suite's own fixture.
    writeFileSync(join(dir, "tests", "seed.spec.ts"), [
      'import { test } from "./fixtures";',
      "",
      'test("seed", async ({ signedIn, page }) => {',
      "  void signedIn;",
      "  void page;",
      "});",
      "",
    ].join("\n"));
    await attachment("init-agents output", out.replace(/\x1b\[[0-9;]*m/g, ""), "text/plain");
    return { dir, specs };
  });
}

export type RunResult = { outcomes: Map<string, string>; raw: any };

/** Runs specs of a workspace with the real runner against `url`. Never the agent's own word. */
export function runSpecs(ws: Workspace, url: string, outDir: string, files: string[]): RunResult {
  const r = spawnSync("npx", ["playwright", "test", "--reporter=json", "--workers=2", `--output=${outDir}`, ...files], {
    cwd: ws.dir, env: { ...process.env, DEMO_URL: url, CI: "" },
    encoding: "utf8", maxBuffer: 64 << 20,
  });
  const raw = JSON.parse(r.stdout);
  const outcomes = new Map<string, string>();
  const walk = (s: any) => {
    for (const x of s.suites ?? []) walk(x);
    for (const spec of s.specs ?? []) {
      const results = spec.tests.flatMap((t: any) => t.results.map((res: any) => res.status));
      const skipped = spec.tests.every((t: any) => t.status === "skipped");
      outcomes.set(spec.title, skipped ? "skipped" : results.length && results.every((x: string) => x === "passed") ? "passed" : "failed");
    }
  };
  for (const s of raw.suites ?? []) walk(s);
  return { outcomes, raw };
}

export function read(ws: Workspace, rel: string): string {
  return readFileSync(join(ws.dir, rel), "utf8");
}

export function diff(a: string, b: string, label: string): string {
  const r = spawnSync("git", ["diff", "--no-index", "--no-color", "--", a, b], { encoding: "utf8" });
  return r.stdout.replaceAll(a, `a/${label}`).replaceAll(b, `b/${label}`);
}

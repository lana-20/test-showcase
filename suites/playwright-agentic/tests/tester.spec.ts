// The agent as a manual tester. It gets a test case in plain English and a
// URL, drives a real browser through a browser CLI (playwright-cli or
// vibium), and returns a verdict.
//
// The oracle is a planted bug. Every goal runs twice, blind: once on the app
// as shipped (the right verdict is pass) and once on a variant with a bug that
// breaks one expectation (the right verdict is fail). An agent that passes
// everything, or fails everything, loses half of these tests.
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdirSync, readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { test, expect } from "@playwright/test";
import { epic, feature, parameter, step, story } from "allure-js-commons";
import { bashCommands, runAgent } from "../lib/claude";
import { variantUrl, type Variant } from "../lib/variants";

const SUITE = join(__dirname, "..");
const BIN = join(SUITE, "node_modules", ".bin");
const GOALS = join(SUITE, "goals");

const VERDICT = {
  type: "object",
  properties: {
    verdict: { enum: ["pass", "fail"] },
    observed: { type: "string", description: "What the page actually showed for each expectation" },
    failed_expectation: { type: "string", description: "The expectation that did not hold, if any" },
  },
  required: ["verdict", "observed"],
  additionalProperties: false,
};

function goal(file: string) {
  const text = readFileSync(join(GOALS, file), "utf8");
  const [, front, body] = /^---\n([\s\S]*?)\n---\n([\s\S]*)$/.exec(text)!;
  const meta = Object.fromEntries(front.split("\n").map((l) => l.split(/:\s*/, 2)));
  return { id: file.replace(/\.md$/, ""), feature: meta.feature, bug: meta.bug as Variant, body: body.trim() };
}

// The two CLIs an agent can drive a browser with. Each is pinned in
// package.json and reached through node_modules/.bin only.
type Driver = {
  id: "playwright-cli" | "vibium";
  allow: string[];
  open(session: string, url: string): string;
  /** Teardown commands, each an argv; together they leave nothing of this session running. */
  close(session: string): string[][];
  how(session: string): string[];
  looked: RegExp;
  acted: RegExp;
  /** True if a command is scoped to this test's own browser session. */
  scoped(cmd: string, session: string): boolean;
};

// Commands that reach past one session; any of them breaks a parallel neighbor.
const GLOBAL = /\s(close-all|kill-all|daemon)\b/;

const DRIVERS: Driver[] = [
  {
    id: "playwright-cli",
    allow: ["Bash(playwright-cli:*)"],
    open: (s, url) => `playwright-cli -s=${s} open ${url} --browser=chromium`,
    close: (s) => [[`-s=${s}`, "close"]],
    how: (s) => [
      `Drive the browser only with playwright-cli, always with the session flag -s=${s}.`,
      `Use \`playwright-cli -s=${s} snapshot\` to see the page and its element refs, then click, fill, press and so on by ref.`,
      "Run `playwright-cli --help` if you need a command.",
    ],
    looked: /\s(snapshot|find)\b/,
    acted: /\s(click|fill|type|press|check|select)\s/,
    scoped: (c, s) => /^playwright-cli\s+--?help\b/.test(c) || c.includes(`-s=${s}`),
  },
  {
    id: "vibium",
    allow: ["Bash(vibium:*)"],
    open: (s, url) => `vibium --headless --session ${s} go ${url}`,
    // `stop` ends the browser; the session's daemon would otherwise idle for 30 minutes.
    close: (s) => [["--session", s, "stop"], ["--session", s, "daemon", "stop"]],
    how: (s) => [
      `Drive the browser only with the vibium CLI, always with the flags --headless --session ${s}.`,
      `Use \`vibium --headless --session ${s} map\` to list the page's interactive elements as @refs, then click, fill, press and so on by @ref; \`text\` reads the page.`,
      "Run `vibium help <command>` if you need a command.",
    ],
    looked: /\s(map|text|a11y-tree|find)\b/,
    acted: /\s(click|fill|type|press|check|select|keys)\s/,
    scoped: (c, s) => /^vibium\s+(help|--help|-h)\b/.test(c) || c.includes(`--session ${s}`),
  },
];
const ONLY = process.env.AGENT_DRIVERS?.split(",");

for (const d of DRIVERS.filter((x) => !ONLY || ONLY.includes(x.id))) {
  for (const g of readdirSync(GOALS).filter((f) => f.endsWith(".md")).sort().map(goal)) {
    for (const [variant, expected] of [["clean", "pass"], [g.bug, "fail"]] as const) {
      test(`${d.id} · ${g.id} · ${variant === "clean" ? "app as shipped → pass" : "planted bug → fail"}`, async ({}, testInfo) => {
        await epic("Agent as tester");
        await feature(`${g.feature} · ${d.id}`);
        await story(g.id);
        await parameter("driver", d.id);
        await parameter("variant", variant);
        await parameter("expected verdict", expected);

        const session = `t${createHash("sha1").update(testInfo.testId).digest("hex").slice(0, 10)}`;
        const cwd = testInfo.outputPath("agent");
        mkdirSync(cwd, { recursive: true });
        const url = variantUrl(variant);
        const prompt = [
          "You are a QA engineer running one manual test case in a real browser.",
          ...d.how(session),
          `Start with: ${d.open(session, url)}`,
          "Do not read the app's source; test it as a user would.",
          "Other tests run in parallel in their own sessions: never run a command without your session flag, and never close-all, kill-all or stop the daemon.",
          "Judge only by what the page shows. The verdict is pass only if every expectation holds; otherwise fail.",
          "",
          "Test case:",
          g.body,
        ].join("\n");

        try {
          const run = await runAgent(`${d.id} · ${g.id}`, {
            prompt, cwd,
            tools: ["Bash"],
            allow: d.allow,
            jsonSchema: VERDICT,
            env: { PATH: `${BIN}:${process.env.PATH}` },
          });

          await step("Oracle: the agent really drove the browser", async () => {
            const cli = bashCommands(run, d.id);
            expect(cli.some((c) => c.includes(url)), "went to the given URL").toBe(true);
            expect(cli.filter((c) => d.acted.test(c)).length, "interacted with the page").toBeGreaterThan(0);
            expect(cli.filter((c) => d.looked.test(c)).length, "looked at the page").toBeGreaterThan(0);
          });
          await step("Oracle: the agent touched only its own browser session", async () => {
            // Atomic tests: this test runs beside others, each in its own session.
            const cli = bashCommands(run, d.id);
            expect(cli.filter((c) => GLOBAL.test(c)), "no command that reaches every session").toEqual([]);
            expect(cli.filter((c) => !d.scoped(c, session)), `every command carries session ${session}`).toEqual([]);
          });
          await step(`Oracle: the verdict is "${expected}"`, async () => {
            expect(run.isError, run.result).toBe(false);
            expect(run.structured?.verdict, JSON.stringify(run.structured)).toBe(expected);
          });
        } finally {
          for (const argv of d.close(session)) {
            try { execFileSync(join(BIN, d.id), argv, { stdio: "ignore", timeout: 15_000 }); } catch {}
          }
        }
      });
    }
  }
}

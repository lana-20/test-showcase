// The agent as a manual tester. It gets a test case in plain English and a
// browser session that is already open on the app, drives it through a
// browser CLI (playwright-cli or vibium), and returns a verdict.
//
// The oracle is a planted bug. Every goal runs twice, blind: once on the app
// as shipped (the right verdict is pass) and once on a variant with a bug that
// breaks one expectation (the right verdict is fail). An agent that passes
// everything, or fails everything, loses half of these tests.
//
// Atomic: the browserSession fixture starts this test's own session before the
// test and quits it after. The agent never opens, closes or leaves it.
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { epic, feature, parameter, step, story } from "allure-js-commons";
import { BIN, type DriverId } from "../lib/session";
import { bashCommands, runAgent } from "../lib/claude";
import { type Variant } from "../lib/variants";
import { expect, test } from "./fixtures";

const GOALS = join(__dirname, "..", "goals");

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

const DRIVERS: DriverId[] = ["playwright-cli", "vibium"];
const ONLY = process.env.AGENT_DRIVERS?.split(",");

for (const driver of DRIVERS.filter((d) => !ONLY || ONLY.includes(d))) {
  for (const g of readdirSync(GOALS).filter((f) => f.endsWith(".md")).sort().map(goal)) {
    for (const [variant, expected] of [["clean", "pass"], [g.bug, "fail"]] as const) {
      test.describe(() => {
        test.use({ driver, variant });

        test(`${driver} · ${g.id} · ${variant === "clean" ? "app as shipped → pass" : "planted bug → fail"}`, async ({ browserSession }, testInfo) => {
          await epic("Agent as tester");
          await feature(`${g.feature} · ${driver}`);
          await story(g.id);
          await parameter("driver", driver);
          await parameter("variant", variant);
          await parameter("expected verdict", expected);

          const run = await runAgent(`${driver} · ${g.id}`, {
            prompt: [
              "You are a QA engineer running one manual test case in a real browser.",
              `A browser session named ${browserSession.name} is already open on the app's sign-in page.`,
              ...browserSession.howTo(),
              "Never open, close or stop a session, and never run a command without your session flag: other tests run in parallel in their own sessions.",
              "Do not read the app's source; test it as a user would.",
              "Judge only by what the page shows. The verdict is pass only if every expectation holds; otherwise fail.",
              "",
              "Test case:",
              g.body,
            ].join("\n"),
            cwd: browserSession.dir, // the session's own folder, where its snapshots land
            tools: ["Bash"],
            allow: browserSession.allow,
            jsonSchema: VERDICT,
            env: { PATH: `${BIN}:${process.env.PATH}` },
          });

          const cli = bashCommands(run, driver);
          await step("Oracle: the agent really drove the browser", async () => {
            expect(cli.filter((c) => browserSession.looked.test(c)).length, "looked at the page").toBeGreaterThan(0);
            expect(cli.filter((c) => browserSession.acted.test(c)).length, "interacted with the page").toBeGreaterThan(0);
          });
          await step("Oracle: the agent stayed inside its own session", async () => {
            expect(cli.filter((c) => browserSession.lifecycle.test(c)), "no session start, quit or global command").toEqual([]);
            expect(cli.filter((c) => !browserSession.scoped(c)), `every command carries ${browserSession.flag}`).toEqual([]);
          });
          await step(`Oracle: the verdict is "${expected}"`, async () => {
            expect(run.isError, run.result).toBe(false);
            expect(run.structured?.verdict, JSON.stringify(run.structured)).toBe(expected);
          });
        });
      });
    }
  }
}

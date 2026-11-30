// One browser session for one test, driven through a browser CLI. The test
// fixture starts it before the test and quits it after, whatever happens.
// The agent only works inside it: it never opens or closes a session.
import { execFileSync, spawnSync } from "node:child_process";
import { mkdirSync } from "node:fs";
import { createHash } from "node:crypto";
import { join } from "node:path";
import { expect } from "@playwright/test";
import { step } from "allure-js-commons";

export const BIN = join(__dirname, "..", "node_modules", ".bin");

export type DriverId = "playwright-cli" | "vibium";

export abstract class BrowserSession {
  abstract readonly driver: DriverId;
  /** The flag(s) every agent command must carry, e.g. "-s=t1a2b". */
  abstract readonly flag: string;
  /** Tools the agent may run without a prompt. */
  abstract readonly allow: string[];
  /** Commands that start, end or reach past a session: the fixture's job, never the agent's. */
  abstract readonly lifecycle: RegExp;
  /** Commands that read the page, and commands that act on it. */
  abstract readonly looked: RegExp;
  abstract readonly acted: RegExp;

  /** `dir` is the test's own folder: the CLI writes its snapshots and logs there, never in a shared one. */
  constructor(readonly name: string, readonly dir: string) {}

  /** A session name unique to one test, so parallel tests never share a browser. */
  static nameFor(testId: string): string {
    return `t${createHash("sha1").update(testId).digest("hex").slice(0, 10)}`;
  }

  protected run(args: string[]): string {
    return execFileSync(join(BIN, this.driver), args, { cwd: this.dir, encoding: "utf8", timeout: 60_000 });
  }

  protected abstract startArgs(url: string): string[];
  protected abstract quitArgs(): string[][];
  abstract isRunning(): boolean;
  /** How to drive this CLI, for the agent's prompt. */
  abstract howTo(): string[];

  async start(url: string): Promise<void> {
    mkdirSync(this.dir, { recursive: true });
    await step(`Start ${this.driver} session ${this.name} at ${url}`, async () => {
      this.run(this.startArgs(url));
      expect(this.isRunning(), "session is running").toBe(true);
    });
  }

  async quit(): Promise<void> {
    await step(`Quit ${this.driver} session ${this.name}`, async () => {
      for (const args of this.quitArgs()) {
        try { this.run(args); } catch { /* already gone; checked below */ }
      }
      expect(this.isRunning(), "nothing of the session is left running").toBe(false);
    });
  }

  /** True if an agent command stays inside this session. */
  scoped(cmd: string): boolean {
    return /^\S+\s+(--?help|help)\b/.test(cmd) || cmd.includes(this.flag);
  }
}

export class PlaywrightCliSession extends BrowserSession {
  readonly driver = "playwright-cli" as const;
  readonly flag = `-s=${this.name}`;
  readonly allow = ["Bash(playwright-cli:*)"];
  readonly lifecycle = /\s(open|close|close-all|kill-all|attach|detach|delete-data)\b/;
  readonly looked = /\s(snapshot|find)\b/;
  readonly acted = /\s(click|fill|type|press|check|select)\s/;

  protected startArgs(url: string) { return [this.flag, "open", url, "--browser=chromium"]; }
  protected quitArgs() { return [[this.flag, "close"]]; }
  isRunning() {
    const out = spawnSync(join(BIN, this.driver), ["list"], { cwd: this.dir, encoding: "utf8" }).stdout;
    return new RegExp(`^- ${this.name}:`, "m").test(out);
  }
  howTo() {
    return [
      `Drive the browser only with playwright-cli, always with the flag ${this.flag}.`,
      `\`playwright-cli ${this.flag} snapshot\` shows the page and its element refs; then click, fill, press and so on by ref, and goto to navigate.`,
      "Run `playwright-cli --help` if you need a command.",
    ];
  }
}

export class VibiumSession extends BrowserSession {
  readonly driver = "vibium" as const;
  readonly flag = `--session ${this.name}`;
  readonly allow = ["Bash(vibium:*)"];
  readonly lifecycle = /\s(start|stop|daemon|launch-test|serve)\b/;
  readonly looked = /\s(map|text|a11y-tree|find)\b/;
  readonly acted = /\s(click|fill|type|press|check|select|keys)\s/;

  protected startArgs(url: string) { return ["--headless", "--session", this.name, "go", url]; }
  // `stop` ends the browser; the session's daemon would otherwise idle for 30 minutes.
  protected quitArgs() { return [["--session", this.name, "stop"], ["--session", this.name, "daemon", "stop"]]; }
  isRunning() {
    return spawnSync(join(BIN, this.driver), ["--session", this.name, "daemon", "status"], { cwd: this.dir }).status === 0;
  }
  howTo() {
    return [
      `Drive the browser only with the vibium CLI, always with the flags --headless ${this.flag}.`,
      `\`vibium --headless ${this.flag} map\` lists the page's interactive elements as @refs; then click, fill, press and so on by @ref, \`text\` reads the page, and \`go\` navigates.`,
      "Run `vibium help <command>` if you need a command.",
    ];
  }
}

export function sessionFor(driver: DriverId, name: string, dir: string): BrowserSession {
  return driver === "vibium" ? new VibiumSession(name, dir) : new PlaywrightCliSession(name, dir);
}

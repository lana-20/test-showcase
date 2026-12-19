// One browser session for one test, driven through a browser CLI: the
// commands a coding agent would type, run here by the test code itself, with
// no model involved. The test fixture starts the session before the test and
// quits it after, whatever happens.
//
// Both CLIs take the same page objects (pages/). They locate elements their
// own way: playwright-cli acts on refs from its accessibility snapshot, so an
// element is found by role and accessible name; the vibium CLI takes a CSS
// selector.
import { execFileSync, spawn, spawnSync, type ChildProcess } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdirSync, openSync, closeSync, readFileSync, existsSync } from "node:fs";
import { join } from "node:path";
import { expect } from "@playwright/test";
import { attachment, step } from "allure-js-commons";

export const BIN = join(__dirname, "..", "node_modules", ".bin");

export type DriverId = "playwright-cli" | "vibium";

/** An element as the page objects name it: by role and accessible name, and by
 *  CSS. With `prefix`, the name only begins this way: a product's link goes on
 *  with its price. */
export type Target = { role: string; name: string; css: string; prefix?: boolean };

export abstract class BrowserSession {
  abstract readonly driver: DriverId;

  /** `dir` is the test's own folder: the CLI writes its snapshots and logs there, never in a shared one. */
  constructor(readonly name: string, readonly dir: string) {}

  /** A session name unique to one test, so parallel tests never share a browser. */
  static nameFor(testId: string): string {
    return `t${createHash("sha1").update(testId).digest("hex").slice(0, 10)}`;
  }

  /** Runs one CLI command in this session, as an Allure step with its output attached. */
  protected async cli(label: string, args: string[]): Promise<string> {
    return step(`${this.driver} ${label}`, async () => {
      const r = spawnSync(join(BIN, this.driver), args, { cwd: this.dir, encoding: "utf8", timeout: 60_000 });
      await attachment("command", [this.driver, ...args].join(" "), "text/plain");
      await attachment("output", (r.stdout || "") + (r.stderr ? `\n[stderr]\n${r.stderr}` : ""), "text/plain");
      if (r.status !== 0 || /^### Error/m.test(r.stdout)) {
        throw new Error(`${this.driver} ${args.join(" ")} failed (exit ${r.status}): ${(r.stderr || r.stdout).slice(0, 500)}`);
      }
      return r.stdout;
    });
  }

  protected abstract startArgs(url: string): string[];
  protected abstract quitArgs(): string[][];
  abstract isRunning(): boolean;
  /** Runs before the first command, e.g. to start a daemon that logs to `dir`. */
  protected async prepare(): Promise<void> {}
  /** Runs after the quit commands, e.g. to wait for that daemon to exit. */
  protected async finish(): Promise<void> {}
  /** A log the session wrote, attached to a failing test. */
  log(): { name: string; text: string } | null { return null; }

  abstract goto(url: string): Promise<void>;
  abstract click(t: Target): Promise<void>;
  abstract fill(t: Target, text: string): Promise<void>;
  /** Choose an option of a select. */
  abstract choose(t: Target, value: string): Promise<void>;
  /** A JSON value computed in the page. */
  abstract read<T>(expression: string): Promise<T>;

  async start(url: string): Promise<void> {
    mkdirSync(this.dir, { recursive: true });
    await step(`Start ${this.driver} session ${this.name} at ${url}`, async () => {
      await this.prepare();
      execFileSync(join(BIN, this.driver), this.startArgs(url), { cwd: this.dir, timeout: 60_000 });
      expect(this.isRunning(), "session is running").toBe(true);
    });
  }

  async quit(): Promise<void> {
    await step(`Quit ${this.driver} session ${this.name}`, async () => {
      for (const args of this.quitArgs()) {
        spawnSync(join(BIN, this.driver), args, { cwd: this.dir, timeout: 60_000 });
      }
      await this.finish();
      expect(this.isRunning(), "nothing of the session is left running").toBe(false);
    });
  }
}

export class PlaywrightCliSession extends BrowserSession {
  readonly driver = "playwright-cli" as const;
  private get flag() { return `-s=${this.name}`; }

  protected startArgs(url: string) { return [this.flag, "open", url, "--browser=chromium"]; }
  protected quitArgs() { return [[this.flag, "close"]]; }
  isRunning() {
    const out = spawnSync(join(BIN, this.driver), ["list"], { cwd: this.dir, encoding: "utf8" }).stdout;
    return new RegExp(`^- ${this.name}:`, "m").test(out);
  }

  /** The ref of the one element with this role and accessible name. Takes fresh
   *  snapshots until one has it: the commands do not wait for an element. */
  private async ref(t: Target): Promise<string> {
    const esc = t.name.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + (t.prefix ? '[^"]*' : "");
    const line = new RegExp(`- '?${t.role} "${esc}"[^\\n]*?\\[ref=((?:f\\d+)?e\\d+)\\]`, "g");
    let refs: string[] = [];
    await expect.poll(async () => {
      const snapshot = await this.cli("snapshot", [this.flag, "snapshot"]);
      refs = [...snapshot.matchAll(line)].map((m) => m[1]);
      return refs.length;
    }, { message: `${t.role} "${t.name}" is in the snapshot once`, timeout: 10_000 }).toBe(1);
    return refs[0];
  }

  async goto(url: string) { await this.cli(`goto ${url}`, [this.flag, "goto", url]); }
  async click(t: Target) { await this.cli(`click ${t.role} "${t.name}"`, [this.flag, "click", await this.ref(t)]); }
  async fill(t: Target, text: string) {
    await this.cli(`fill ${t.role} "${t.name}"`, [this.flag, "fill", await this.ref(t), text]);
  }
  async choose(t: Target, value: string) {
    await this.cli(`select ${t.role} "${t.name}"`, [this.flag, "select", await this.ref(t), value]);
  }
  async read<T>(expression: string): Promise<T> {
    // --raw prints the value as JSON: here, the JSON string that holds our JSON.
    const out = await this.cli(`eval ${expression}`, [this.flag, "--raw", "eval", `JSON.stringify(${expression})`]);
    return JSON.parse(JSON.parse(out.trim()));
  }
}

export class VibiumSession extends BrowserSession {
  readonly driver = "vibium" as const;
  private daemon?: ChildProcess;
  private get logPath() { return join(this.dir, "vibium-daemon.log"); }

  /** The session's daemon runs in the foreground with --verbose, logging to the test's own folder. */
  protected async prepare() {
    const fd = openSync(this.logPath, "a");
    this.daemon = spawn(join(BIN, this.driver),
      ["--headless", "--verbose", "--session", this.name, "daemon", "start", "--foreground"],
      { cwd: this.dir, stdio: ["ignore", fd, fd] });
    closeSync(fd);
    await expect.poll(() => this.isRunning(), { message: "vibium daemon is up", timeout: 15_000 }).toBe(true);
  }

  protected async finish() {
    const d = this.daemon;
    if (d && d.exitCode === null && d.signalCode === null) {
      await new Promise<void>((resolve) => {
        const timer = setTimeout(() => { d.kill("SIGKILL"); resolve(); }, 10_000);
        d.once("exit", () => { clearTimeout(timer); resolve(); });
      });
    }
  }

  log() {
    return existsSync(this.logPath) ? { name: "vibium daemon log", text: readFileSync(this.logPath, "utf8") } : null;
  }

  protected startArgs(url: string) { return ["--headless", "--session", this.name, "go", url]; }
  // `stop` ends the browser; the session's daemon would otherwise idle for 30 minutes.
  protected quitArgs() { return [["--session", this.name, "stop"], ["--session", this.name, "daemon", "stop"]]; }
  isRunning() {
    return spawnSync(join(BIN, this.driver), ["--session", this.name, "daemon", "status"], { cwd: this.dir }).status === 0;
  }

  private s(...args: string[]) { return ["--headless", "--session", this.name, ...args]; }

  async goto(url: string) { await this.cli(`go ${url}`, this.s("go", url)); }
  async click(t: Target) { await this.cli(`click ${t.css}`, this.s("click", t.css)); }
  async fill(t: Target, text: string) { await this.cli(`fill ${t.css}`, this.s("fill", t.css, text)); }
  async choose(t: Target, value: string) { await this.cli(`select ${t.css}`, this.s("select", t.css, value)); }
  async read<T>(expression: string): Promise<T> {
    // vibium eval prints the value itself: our JSON, as text.
    const out = await this.cli(`eval ${expression}`, this.s("eval", `JSON.stringify(${expression})`));
    return JSON.parse(out.trim());
  }
}

export function sessionFor(driver: DriverId, name: string, dir: string): BrowserSession {
  return driver === "vibium" ? new VibiumSession(name, dir) : new PlaywrightCliSession(name, dir);
}

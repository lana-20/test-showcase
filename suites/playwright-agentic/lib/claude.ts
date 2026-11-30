// Runs Claude Code headless (`claude -p`) and records what the agent did.
//
// Auth is the Claude subscription, never an API key: locally the CLI's own
// login, in CI the CLAUDE_CODE_OAUTH_TOKEN made by `claude setup-token`.
// ANTHROPIC_API_KEY is removed from the child's environment, because the CLI
// would bill it instead of the subscription.
import { spawn } from "node:child_process";
import { mkdirSync } from "node:fs";
import { attachment, step } from "allure-js-commons";

export type ToolCall = { name: string; input: unknown };

export type AgentRun = {
  result: string;
  structured: any;
  toolCalls: ToolCall[];
  turns: number;
  durationMs: number;
  isError: boolean;
  model: string;
  exitCode: number | null;
  stderr: string;
};

export type AgentOptions = {
  prompt: string;
  cwd: string;
  /** Built-in tools to offer, e.g. ["Bash", "Read"]; [] offers none. */
  tools: string[];
  /** Tools that run without a permission prompt, e.g. ["Bash(playwright-cli:*)"]. */
  allow: string[];
  /** Runs one of the project's .claude/agents as the main agent. */
  agent?: string;
  mcpConfig?: string;
  jsonSchema?: object;
  model?: string;
  timeoutMs?: number;
  env?: Record<string, string>;
};

export const MODEL = process.env.AGENT_MODEL ?? "sonnet";

export async function runAgent(label: string, o: AgentOptions): Promise<AgentRun> {
  return step(`Agent: ${label}`, async () => {
    const args = [
      "-p", o.prompt,
      "--model", o.model ?? MODEL,
      "--output-format", "stream-json", "--verbose",
      "--no-session-persistence",
      // Project settings only: the suite's own .claude/agents, none of the
      // user's hooks, memory or plugins.
      "--setting-sources", "project",
      "--tools", o.tools.length ? o.tools.join(",") : "",
      ...(o.allow.length ? ["--allowedTools", ...o.allow] : []),
      ...(o.agent ? ["--agent", o.agent] : []),
      ...(o.mcpConfig ? ["--mcp-config", o.mcpConfig, "--strict-mcp-config"] : ["--strict-mcp-config"]),
      ...(o.jsonSchema ? ["--json-schema", JSON.stringify(o.jsonSchema)] : []),
    ];
    const env: NodeJS.ProcessEnv = { ...process.env, ...o.env };
    delete env.ANTHROPIC_API_KEY;
    delete env.CLAUDECODE; // a nested session would otherwise refuse to start
    delete env.VIBIUM_BIN_PATH; // use the pinned binary from node_modules, not a dev build
    mkdirSync(o.cwd, { recursive: true });
    const events: any[] = [];
    let stderr = "";
    const started = Date.now();
    // Start: claude runs in its own process group, so quitting it also ends
    // everything it started (the test MCP server and that server's browser).
    let pgid = 0;
    const exitCode = await step("Claude Code session: start and run to its result", async () => new Promise<number | null>((resolve, reject) => {
      const child = spawn("claude", args, { cwd: o.cwd, env, stdio: ["ignore", "pipe", "pipe"], detached: true });
      pgid = child.pid ?? 0;
      let buf = "";
      child.stdout.on("data", (d) => {
        buf += d;
        let nl;
        while ((nl = buf.indexOf("\n")) >= 0) {
          const line = buf.slice(0, nl).trim();
          buf = buf.slice(nl + 1);
          if (line) try { events.push(JSON.parse(line)); } catch { stderr += `[non-JSON stdout] ${line}\n`; }
        }
      });
      child.stderr.on("data", (d) => (stderr += d));
      const timer = setTimeout(() => killGroup(pgid, "SIGTERM"), o.timeoutMs ?? 300_000);
      child.on("error", reject);
      child.on("close", (code) => { clearTimeout(timer); resolve(code); });
    }));
    await quitGroup(pgid);

    const toolCalls: ToolCall[] = [];
    for (const e of events) {
      if (e.type !== "assistant") continue;
      for (const c of e.message?.content ?? []) {
        if (c.type === "tool_use") toolCalls.push({ name: c.name, input: c.input });
      }
    }
    const res = events.find((e) => e.type === "result") ?? {};
    const init = events.find((e) => e.type === "system" && e.subtype === "init") ?? {};
    const run: AgentRun = {
      result: res.result ?? "",
      structured: res.structured_output ?? null,
      toolCalls,
      turns: res.num_turns ?? 0,
      durationMs: res.duration_ms ?? Date.now() - started,
      isError: res.is_error ?? true,
      model: init.model ?? "",
      exitCode,
      stderr,
    };
    await attachment("agent summary", JSON.stringify({
      model: run.model, turns: run.turns, durationMs: run.durationMs, isError: run.isError, exitCode,
      toolCalls: toolCalls.length, structured: run.structured, result: run.result,
    }, null, 2), "application/json");
    await attachment("agent tool calls", toolCalls.map((t, i) =>
      `${String(i + 1).padStart(3)}. ${t.name} ${JSON.stringify(t.input)}`).join("\n") || "(none)", "text/plain");
    if (stderr.trim()) await attachment("agent stderr", stderr, "text/plain");
    if (!events.some((e) => e.type === "result")) {
      throw new Error(`claude -p ended without a result (exit ${exitCode}). stderr: ${stderr.slice(-800)}`);
    }
    return run;
  });
}

function killGroup(pgid: number, signal: NodeJS.Signals) {
  try { process.kill(-pgid, signal); } catch { /* the group is already gone */ }
}

function groupAlive(pgid: number): boolean {
  try { process.kill(-pgid, 0); return true; } catch { return false; }
}

/** Quit: end whatever the session left behind, then prove nothing of it is running. */
async function quitGroup(pgid: number) {
  await step("Quit Claude Code session (its MCP server and browsers too)", async () => {
    if (!pgid) return;
    killGroup(pgid, "SIGTERM");
    for (let i = 0; i < 50 && groupAlive(pgid); i++) await new Promise((r) => setTimeout(r, 100));
    killGroup(pgid, "SIGKILL");
    await new Promise((r) => setTimeout(r, 100));
    if (groupAlive(pgid)) throw new Error(`processes of Claude Code session (group ${pgid}) are still running`);
  });
}

/** Commands the agent ran through Bash that start with `prefix`. */
export function bashCommands(run: AgentRun, prefix: string): string[] {
  return run.toolCalls
    .filter((t) => t.name === "Bash")
    .map((t) => String((t.input as any)?.command ?? ""))
    .filter((c) => c.trim().startsWith(prefix));
}

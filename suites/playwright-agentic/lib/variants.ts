// Which demo-app variant lives under which opaque path. The tokens are random
// per run (set once by the config, inherited by the workers), so neither the
// agent nor a cached answer can map a URL to "the buggy one".
import { randomBytes } from "node:crypto";

export const VARIANT_NAMES = ["clean", "confirm-count", "search-case", "duplicate-task", "rename-reserve"] as const;
export type Variant = (typeof VARIANT_NAMES)[number];

export function ensureTokens(): Record<string, Variant> {
  if (!process.env.TIDEPOOL_VARIANTS) {
    const map: Record<string, Variant> = {};
    for (const name of VARIANT_NAMES) map[randomBytes(4).toString("hex")] = name;
    process.env.TIDEPOOL_VARIANTS = JSON.stringify(map);
  }
  return JSON.parse(process.env.TIDEPOOL_VARIANTS);
}

export const PORT = Number(process.env.DEMO_PORT ?? 4180);
export const ORIGIN = `http://127.0.0.1:${PORT}`;

/** The base URL an agent or a generated test is pointed at for one variant. */
export function variantUrl(name: Variant): string {
  const token = Object.entries(ensureTokens()).find(([, v]) => v === name)?.[0];
  if (!token) throw new Error(`no token for variant ${name}`);
  return `${ORIGIN}/v/${token}/`;
}

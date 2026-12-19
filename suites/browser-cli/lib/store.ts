// Where the store under test is, and which of its planted bugs the suite uses
// (demo-app/shop/store.js names them all).
export const PORT = Number(process.env.DEMO_PORT ?? 4180);
export const ORIGIN = `http://127.0.0.1:${PORT}`;

export const BUGS = ["tax-before-discount", "expired-accepted", "stale-badge", "declined-succeeds"] as const;
export type Bug = (typeof BUGS)[number];

/** The store, as shipped or with one planted bug on. */
export const storeUrl = (bug?: Bug) => `${ORIGIN}/shop/index.html${bug ? `?bugs=${bug}` : ""}`;

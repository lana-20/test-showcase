// Where the store under test is. SHOP_BUGS plants bugs in it by name
// (demo-app/shop/store.js), to see the test fail.
export const PORT = Number(process.env.DEMO_PORT ?? 4180);
export const ORIGIN = `http://127.0.0.1:${PORT}`;

const bugs = process.env.SHOP_BUGS;
export const STORE_URL = `${ORIGIN}/shop/index.html${bugs ? `?bugs=${bugs}` : ""}`;

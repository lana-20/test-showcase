// Variants of the demo app for the browser CLI suite: planted bugs and one
// harmless UI change, served under opaque paths so a test cannot tell
// from the URL which variant it is testing.
//
//   TIDEPOOL_VARIANTS='{"k3j9":"clean","a8d2":"confirm-count"}' node serve.mjs
//   -> /v/k3j9/... is the app as shipped, /v/a8d2/... has the bug.
//
// Each patch must match its file exactly once. A patch that no longer
// matches would serve the clean app under a bug's name, so the server
// refuses to start instead.
import { readFileSync } from "node:fs";
import { join } from "node:path";

export const FAULTS = {
  clean: { kind: "clean", patches: [] },
  // Bugs: a correct test of the behavior must fail on these.
  "confirm-count": {
    kind: "bug",
    about: "The confirmation reports one device fewer than were reserved.",
    patches: [{ file: "app.js", from: "const n = cart.length;", to: "const n = Math.max(cart.length - 1, 1);" }],
  },
  "search-case": {
    kind: "bug",
    about: "Search is case-sensitive, so lowercase queries miss capitalized names.",
    patches: [{ file: "app.js", from: "d.name.toLowerCase().includes(q)", to: "d.name.includes(q)" }],
  },
  "duplicate-task": {
    kind: "bug",
    about: "A task that differs only in case is accepted as a new task.",
    patches: [{ file: "app.js", from: "t.title.toLowerCase() === title.toLowerCase()", to: "t.title === title" }],
  },
  // A UI change, not a bug: the right fix is in the test's page object.
  "rename-reserve": {
    kind: "change",
    about: 'The "Reserve devices" button is now labeled "Book devices".',
    patches: [{ file: "catalog.html", from: ">Reserve devices</button>", to: ">Book devices</button>" }],
  },
};

export function loadVariants(root, json) {
  const tokens = json ? JSON.parse(json) : {};
  const patched = new Map(); // `${token}/${file}` -> Buffer
  for (const [token, name] of Object.entries(tokens)) {
    const fault = FAULTS[name];
    if (!fault) throw new Error(`unknown variant "${name}"`);
    if (!/^[a-z0-9]{4,16}$/.test(token)) throw new Error(`bad variant token "${token}"`);
    for (const p of fault.patches) {
      const text = readFileSync(join(root, p.file), "utf8");
      const hits = text.split(p.from).length - 1;
      if (hits !== 1) throw new Error(`variant "${name}": patch matches ${p.file} ${hits} times, not once`);
      const key = `${token}/${p.file}`;
      patched.set(key, Buffer.from((patched.get(key)?.toString() ?? text).replace(p.from, p.to)));
    }
  }
  return {
    // Returns [token, rest] for /v/<token>/rest, or null.
    match(path) {
      const m = /^\/v\/([a-z0-9]+)(\/.*)?$/.exec(path);
      return m && m[1] in tokens ? [m[1], m[2] ?? "/"] : null;
    },
    patchedFile(token, file) { return patched.get(`${token}/${file}`) ?? null; },
  };
}

// A dependency-free server for the web store and its API: node serve.mjs [port]
// SHOP_BUGS plants bugs in the API by name (shop/store.js), to see its tests fail.
import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { extname, join, normalize } from "node:path";
import { fileURLToPath } from "node:url";
import { createApi } from "./api/api.mjs";

const root = fileURLToPath(new URL(".", import.meta.url));
const port = Number(process.argv[2] ?? process.env.PORT ?? 8080);
const types = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".jpg": "image/jpeg", ".svg": "image/svg+xml" };
const api = createApi({ bugs: new Set(process.env.SHOP_BUGS?.split(",").filter(Boolean)) });

createServer(async (req, res) => {
  if (/^\/api(\/|\?|$)/.test(req.url)) { await api(req, res); return; }
  const path = normalize(decodeURIComponent(new URL(req.url, "http://x").pathname)).replace(/^(\.\.[/\\])+/, "");
  const file = join(root, path.endsWith("/") ? `${path}index.html` : path);
  if (!file.startsWith(root)) { res.writeHead(403).end(); return; }
  try {
    const body = await readFile(file);
    res.writeHead(200, { "content-type": types[extname(file)] ?? "application/octet-stream", "cache-control": "no-store" });
    res.end(body);
  } catch {
    res.writeHead(404, { "content-type": "text/plain" }).end("not found");
  }
}).listen(port, "0.0.0.0", () => console.log(`demo app on http://0.0.0.0:${port}/`));

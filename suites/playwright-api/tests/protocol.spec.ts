// Requests that are wrong before the store's rules come into it.
import { expect, test } from "./fixtures";

const JSON_TYPE = { "content-type": "application/json" };

test("a body that isn't a JSON object is refused", async ({ api }) => {
  await expect(await api.send("POST", "cart/items", Buffer.from("{oops"), JSON_TYPE)).toBeProblem(400, "The body isn't valid JSON.");
  await expect(await api.send("POST", "cart/items", Buffer.from("[1]"), JSON_TYPE)).toBeProblem(400, "The body must be a JSON object.");
});

test("a body that isn't sent as JSON is refused", async ({ api }) => {
  const body = Buffer.from('{"product":"mug","quantity":1}');
  await expect(await api.send("POST", "cart/items", body, { "content-type": "text/plain" })).toBeProblem(415, "Send the body as application/json.");
});

test("a body over 64 KB is refused", async ({ api }) => {
  await expect(await api.send("POST", "cart/items", { product: "x".repeat(70_000) })).toBeProblem(413, "Send at most 65536 bytes.");
});

test("a wrong method is told the right ones", async ({ guest }) => {
  const response = await guest.send("DELETE", "products");
  await expect(response).toBeProblem(405, "Use GET.");
  expect(response.headers().allow).toBe("GET");
});

test("an unknown address is not found", async ({ guest }) => {
  await expect(await guest.send("GET", "coupons")).toBeProblem(404, "There is nothing at this address.");
});

test("an answer is never cached", async ({ api }) => {
  expect((await api.cart()).headers()["cache-control"]).toBe("no-store");
});

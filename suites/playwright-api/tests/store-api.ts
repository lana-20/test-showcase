// The store API as its tests use it: one method per endpoint. The methods send
// and return; the tests decide what the answer should have been.
import { randomUUID } from "node:crypto";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import type { APIRequestContext } from "@playwright/test";

export type Item = { product: string; variant?: string; quantity: number; recipientEmail?: string };
export type Address = { name: string; street: string; city: string; state: string; zip: string; email: string };
export type Card = { number: string; expiry: string; cvc: string; name: string };

/** The purchase every suite makes: its inputs and expected texts. */
export const PURCHASE: {
  input: { items: { product: string; size?: string; quantity: number }[]; code: string; delivery: string; address: Address; card: Card };
  expected: { cartCount: number; codeMessage: string; orderNumber: string; summary: Record<"merchandise" | "discount" | "shipping" | "tax" | "total", string> };
} = JSON.parse(readFileSync(join(__dirname, "../../common/purchase.json"), "utf8"));

/** The requests every API suite makes. */
export const CASES: {
  protected: [method: string, path: string][];
  refusedItems: { what: string; item: object; errors: Record<string, string> }[];
  declinedCards: { number: string; why: string }[];
  invalidCards: { what: string; change: Partial<Card>; errors: Record<string, string> }[];
} = JSON.parse(readFileSync(join(__dirname, "../../common/api-cases.json"), "utf8"));

export class StoreApi {
  constructor(private readonly request: APIRequestContext, readonly token?: string) {}

  /** The same API as someone else: another token, or none. */
  as(token?: string) { return new StoreApi(this.request, token); }

  send(method: string, path: string, data?: unknown, headers: Record<string, string> = {}) {
    const auth: Record<string, string> = this.token ? { authorization: `Bearer ${this.token}` } : {};
    return this.request.fetch(`api/${path}`, { method, data, headers: { ...auth, ...headers } });
  }

  products() { return this.send("GET", "products"); }
  product(id: string) { return this.send("GET", `products/${id}`); }
  register(email: string, password: string) { return this.send("POST", "customers", { email, password }); }
  signIn(email: string, password: string, ttlSeconds?: number) { return this.send("POST", "sessions", { email, password, ttlSeconds }); }
  signOut() { return this.send("DELETE", "sessions/current"); }
  cart() { return this.send("GET", "cart"); }
  add(item: Item) { return this.send("POST", "cart/items", item); }
  setQuantity(key: string, quantity: number) { return this.send("PATCH", `cart/items/${key}`, { quantity }); }
  remove(key: string) { return this.send("DELETE", `cart/items/${key}`); }
  applyCode(code: string) { return this.send("POST", "cart/code", { code }); }
  removeCode() { return this.send("DELETE", "cart/code"); }
  deliver(method: string | undefined, address: Partial<Address>) { return this.send("PUT", "cart/delivery", { method, address }); }
  placeOrder(card: Partial<Card>, key: string = randomUUID()) { return this.send("POST", "orders", { card }, { "idempotency-key": key }); }
  orders() { return this.send("GET", "orders"); }
  order(id: string) { return this.send("GET", `orders/${id}`); }
}

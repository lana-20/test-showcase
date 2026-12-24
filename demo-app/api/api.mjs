// Morpho Market's REST API, for the API tests. It has no rules of its own:
// prices, codes, stock limits and orders come from the web store's store.js.
// Everything is kept in memory and gone when the server stops. The accounts and
// cards are test data: never point real customers at this.
import { createHash, randomBytes, randomUUID, scryptSync, timingSafeEqual } from "node:crypto";
import {
  addressErrors, cardErrors, cardOutcome, CATALOG, lineKey, lineLabel, normalizeCode, product, Shop, TAX, unitPrice, validEmail,
} from "../shop/store.js";

const MAX_BODY = 64 * 1024;
const SESSION_SECONDS = 3600;
const METHODS = ["standard", "express", "pickup"];
const TITLES = {
  400: "Bad request", 401: "Not signed in", 402: "Payment declined", 404: "Not found", 405: "Method not allowed",
  409: "Conflict", 413: "Body too large", 415: "Unsupported media type", 422: "Invalid data", 500: "Server error",
};

/** An error answer: application/problem+json, as RFC 9457 describes it. */
class Problem extends Error {
  constructor(status, detail, { errors, headers = {} } = {}) {
    super(detail);
    Object.assign(this, { status, errors, headers });
  }
}
const invalid = (errors) => new Problem(422, "Some fields are missing or wrong.", { errors });

const isObject = (v) => typeof v === "object" && v !== null && !Array.isArray(v);
const text = (v) => (typeof v === "string" ? v : "");
const sha256 = (v) => createHash("sha256").update(v).digest("hex");
const hashPassword = (password, salt) => scryptSync(password, salt, 32);

async function readJson(req) {
  if (!/^application\/json\s*(;|$)/i.test(req.headers["content-type"] ?? "")) {
    throw new Problem(415, "Send the body as application/json.");
  }
  const chunks = [];
  let size = 0;
  for await (const chunk of req) {
    size += chunk.length;
    // Keep reading past the limit, but keep nothing, so the client gets the answer.
    if (size <= MAX_BODY) chunks.push(chunk);
  }
  if (size > MAX_BODY) throw new Problem(413, `Send at most ${MAX_BODY} bytes.`);
  let body;
  try { body = JSON.parse(Buffer.concat(chunks).toString("utf8")); } catch { throw new Problem(400, "The body isn't valid JSON."); }
  if (!isObject(body)) throw new Problem(400, "The body must be a JSON object.");
  return body;
}

// ---- what the API shows of a product, a cart and an order. Amounts are integer cents.

const soldOut = (p, variant) => Boolean(p.soldOut || p.soldOutVariants?.includes(variant));

const productView = (p, bugs) => ({
  id: p.id, name: p.name, category: p.category, description: p.blurb,
  price: p.digital ? null : p.cents, inStock: !p.soldOut,
  variants: (p.variants ?? []).map((v) => ({
    id: v.id, label: v.label, price: unitPrice({ id: p.id, variant: v.id }, bugs), inStock: !soldOut(p, v.id),
  })),
});

const lineView = (l, bugs) => ({
  key: lineKey(l), product: l.id, variant: l.variant, name: lineLabel(l), quantity: l.qty,
  unitPrice: unitPrice(l, bugs), recipientEmail: l.email,
});

const amountsView = ({ merch, discount, shipping, tax, gift, total }) =>
  ({ currency: "USD", merchandise: merch, discount, shipping, tax, giftCards: gift, total });

export function createApi({ bugs = new Set() } = {}) {
  const customers = new Map(); // email -> customer
  const sessions = new Map(); // sha256 of the token -> { customer, expires }

  /** The delivery chosen, while it still covers the cart: gift cards alone need no
   *  method, so a choice made for them doesn't cover a mug added later. */
  const deliveryFor = ({ shop, delivery }) => (delivery && (delivery.method || !shop.physical) ? delivery : null);

  const cartView = (customer) => {
    const { shop } = customer;
    const delivery = shop.cart.length ? deliveryFor(customer) : null;
    const chosen = delivery && shop.order(delivery.method, delivery.address);
    return {
      items: shop.cart.map((l) => lineView(l, bugs)),
      itemCount: shop.badge,
      code: shop.code,
      codeMessage: shop.codeMessage?.text ?? null,
      delivery: chosen && { method: chosen.method, address: chosen.address },
      weightGrams: shop.cart.reduce((grams, l) => grams + product(l.id).grams * l.qty, 0),
      amounts: chosen && amountsView(chosen),
    };
  };

  const orderView = (o) => ({
    id: o.id, number: o.number, placedAt: o.placedAt, items: o.lines.map((l) => lineView(l, bugs)),
    code: o.code, delivery: { method: o.method, address: o.address }, amounts: amountsView(o),
  });

  function signedIn(req) {
    const refuse = (detail) => new Problem(401, detail, { headers: { "www-authenticate": 'Bearer realm="morpho-market"' } });
    const token = (req.headers.authorization ?? "").match(/^Bearer ([\w-]+)$/i)?.[1];
    if (!token) throw refuse("Send a session token: Authorization: Bearer <token>.");
    const session = sessions.get(sha256(token));
    if (!session || session.expires <= Date.now()) throw refuse("The session token is unknown or has expired.");
    return { customer: session.customer, token };
  }

  function checkQuantity(quantity, already, { maxQty }) {
    if (!Number.isInteger(quantity) || quantity < 1 || quantity > maxQty) {
      throw invalid({ quantity: "Enter a whole number from 1 to 10." });
    }
    if (already + quantity > maxQty) throw new Problem(409, "The cart holds at most 10 of an item.");
  }

  function lineOf(shop, key) {
    const line = shop.cart.find((l) => lineKey(l) === key);
    if (!line) throw new Problem(404, "That item isn't in the cart.");
    return line;
  }

  const routes = {
    "GET /products": () => ({ body: { products: CATALOG.map((p) => productView(p, bugs)) } }),

    "GET /products/:id": ({ id }) => {
      const p = product(id);
      if (!p) throw new Problem(404, "There is no such product.");
      return { body: productView(p, bugs) };
    },

    "POST /customers": async (_, { req }) => {
      const body = await readJson(req);
      const email = text(body.email).trim().toLowerCase();
      const errors = {};
      if (!validEmail(email)) errors.email = "Enter a valid email address.";
      if (text(body.password).length < 8) errors.password = "Use at least 8 characters.";
      if (Object.keys(errors).length) throw invalid(errors);
      if (customers.has(email)) throw new Problem(409, "That email already has an account.");
      const salt = randomBytes(16);
      const customer = {
        id: randomUUID(), email, salt, password: hashPassword(body.password, salt),
        shop: new Shop({ getItem: () => null, setItem: () => {} }, bugs), delivery: null, orders: [], placedWith: new Map(),
      };
      customers.set(email, customer);
      return { status: 201, body: { id: customer.id, email } };
    },

    "POST /sessions": async (_, { req }) => {
      const body = await readJson(req);
      const seconds = body.ttlSeconds ?? SESSION_SECONDS;
      if (!Number.isInteger(seconds) || seconds < 1 || seconds > SESSION_SECONDS) {
        throw invalid({ ttlSeconds: `Enter a whole number from 1 to ${SESSION_SECONDS}.` });
      }
      const customer = customers.get(text(body.email).trim().toLowerCase());
      const given = hashPassword(text(body.password), customer?.salt ?? "nobody");
      // The same answer for both, so it can't be used to find out who has an account.
      if (!customer || !timingSafeEqual(given, customer.password)) throw new Problem(401, "The email or the password is wrong.");
      const token = randomBytes(32).toString("base64url");
      const expires = Date.now() + seconds * 1000;
      sessions.set(sha256(token), { customer, expires });
      return { status: 201, body: { token, expiresAt: new Date(expires).toISOString() } };
    },

    "DELETE /sessions/current": (_, { token }) => {
      sessions.delete(sha256(token));
      return { status: 204 };
    },

    "GET /cart": (_, { customer }) => ({ body: cartView(customer) }),

    "POST /cart/items": async (_, { req, customer }) => {
      const { shop } = customer;
      const body = await readJson(req);
      const p = product(body.product);
      if (!p) throw invalid({ product: "There is no such product." });
      const variant = body.variant ?? null;
      if (p.variants ? !p.variants.some((v) => v.id === variant) : variant !== null) {
        throw invalid({ variant: p.variants ? `Choose one of: ${p.variants.map((v) => v.id).join(", ")}.` : "This product has no variants." });
      }
      const email = p.digital ? text(body.recipientEmail).trim() : null;
      if (p.digital && !validEmail(email)) throw invalid({ recipientEmail: "Enter a valid email address." });
      const key = lineKey({ id: p.id, variant });
      checkQuantity(body.quantity, shop.cart.find((l) => lineKey(l) === key)?.qty ?? 0, shop);
      if (soldOut(p, variant) && !bugs.has("out-of-stock-addable")) throw new Problem(409, "That item is out of stock.");
      shop.add(p.id, variant, body.quantity, email);
      return { status: 201, body: cartView(customer) };
    },

    "PATCH /cart/items/:key": async ({ key }, { req, customer }) => {
      const body = await readJson(req);
      lineOf(customer.shop, key);
      checkQuantity(body.quantity, 0, customer.shop);
      customer.shop.setQty(key, body.quantity);
      return { body: cartView(customer) };
    },

    "DELETE /cart/items/:key": ({ key }, { customer }) => {
      lineOf(customer.shop, key);
      customer.shop.setQty(key, 0);
      return { body: cartView(customer) };
    },

    "POST /cart/code": async (_, { req, customer }) => {
      const { shop } = customer;
      const code = normalizeCode(text((await readJson(req)).code));
      if (!code) throw invalid({ code: "Enter a code." });
      if (!shop.cart.length) throw new Problem(409, "The cart is empty.");
      shop.applyCode(code);
      if (shop.codeMessage.error) throw invalid({ code: shop.codeMessage.text });
      return { body: cartView(customer) };
    },

    "DELETE /cart/code": (_, { customer }) => {
      customer.shop.removeCode();
      return { body: cartView(customer) };
    },

    "PUT /cart/delivery": async (_, { req, customer }) => {
      const { shop } = customer;
      const body = await readJson(req);
      if (!shop.cart.length) throw new Problem(409, "The cart is empty.");
      const method = shop.physical ? body.method : null; // gift cards go by email
      if (shop.physical && !METHODS.includes(method)) throw invalid({ method: `Choose one of: ${METHODS.join(", ")}.` });
      const given = isObject(body.address) ? body.address : {};
      const address = Object.fromEntries(["name", "street", "city", "state", "zip", "email"].map((f) => [f, text(given[f]).trim()]));
      const errors = addressErrors(address, method);
      if (address.state && !Object.hasOwn(TAX, address.state)) errors.state = "Choose a state.";
      if (Object.keys(errors).length) throw invalid(errors);
      customer.delivery = { method, address };
      return { body: cartView(customer) };
    },

    // Placing an order needs an Idempotency-Key. The same key and body again get
    // the same order back, so a client that lost the answer can safely ask again.
    "POST /orders": async (_, { req, customer }) => {
      const { shop, orders, placedWith } = customer;
      const key = req.headers["idempotency-key"];
      if (!key) throw new Problem(400, "Send an Idempotency-Key header.");
      const body = await readJson(req);
      const fingerprint = sha256(JSON.stringify(body));
      const before = placedWith.get(key);
      if (before && before.fingerprint !== fingerprint) throw new Problem(422, "That Idempotency-Key was used for a different order.");
      const place = (order) => {
        const placed = { ...shop.place(order), id: randomUUID(), placedAt: new Date().toISOString() };
        orders.unshift(placed);
        return placed;
      };
      if (before) {
        const { number, id, placedAt, ...again } = before.order;
        const order = bugs.has("double-order") ? place(again) : before.order;
        return { status: 201, body: orderView(order), headers: { "idempotency-replayed": "true", location: `/api/orders/${order.id}` } };
      }

      if (!shop.cart.length) throw new Problem(409, "The cart is empty.");
      const delivery = deliveryFor(customer);
      if (!delivery) throw new Problem(409, "Choose a delivery method and address first.");
      const given = isObject(body.card) ? body.card : {};
      const card = { cardNumber: text(given.number), cardExpiry: text(given.expiry), cardCvc: text(given.cvc), cardName: text(given.name) };
      const errors = cardErrors(card);
      if (Object.keys(errors).length) {
        throw invalid(Object.fromEntries(Object.entries(errors).map(([f, why]) => [`card.${f.slice(4).toLowerCase()}`, why])));
      }
      const declined = cardOutcome(card.cardNumber, bugs);
      if (declined) throw new Problem(402, declined);

      const order = place(shop.order(delivery.method, delivery.address));
      customer.delivery = null;
      placedWith.set(key, { fingerprint, order });
      return { status: 201, body: orderView(order), headers: { location: `/api/orders/${order.id}` } };
    },

    "GET /orders": (_, { customer }) => ({ body: { orders: customer.orders.map(orderView) } }),

    "GET /orders/:id": ({ id }, { customer }) => {
      // Another customer's order gets the same answer as one that doesn't exist.
      const order = customer.orders.find((o) => o.id === id);
      if (!order) throw new Problem(404, "There is no such order.");
      return { body: orderView(order) };
    },
  };

  const PUBLIC = new Set(["GET /products", "GET /products/:id", "POST /customers", "POST /sessions"]);
  const table = Object.entries(routes).map(([name, run]) => {
    const [method, path] = name.split(" ");
    return { name, method, run, pattern: new RegExp(`^${path.replace(/:(\w+)/g, "(?<$1>[^/]+)")}$`) };
  });

  async function answer(req) {
    const path = new URL(req.url, "http://x").pathname.replace(/^\/api/, "");
    const matches = table.filter((r) => r.pattern.test(path));
    if (!matches.length) throw new Problem(404, "There is nothing at this address.");
    const route = matches.find((r) => r.method === req.method);
    if (!route) throw new Problem(405, `Use ${matches.map((r) => r.method).join(" or ")}.`, { headers: { allow: matches.map((r) => r.method).join(", ") } });
    const who = PUBLIC.has(route.name) ? {} : signedIn(req);
    return route.run(path.match(route.pattern).groups ?? {}, { req, ...who });
  }

  /** Answers a request whose path starts with /api/. */
  return async function handle(req, res) {
    let status, body, headers;
    try {
      ({ status = 200, body, headers = {} } = await answer(req));
      headers = { "content-type": "application/json; charset=utf-8", ...headers };
    } catch (error) {
      const known = error instanceof Problem;
      if (!known) console.error(error);
      status = known ? error.status : 500;
      body = { type: "about:blank", title: TITLES[status], status, detail: known ? error.message : "Something went wrong.", errors: error.errors };
      headers = { "content-type": "application/problem+json; charset=utf-8", ...error.headers };
    }
    if (status === 204) delete headers["content-type"];
    res.writeHead(status, { "cache-control": "no-store", ...headers });
    res.end(status === 204 ? undefined : JSON.stringify(body));
  };
}

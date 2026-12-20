// The web store against Morpho Market's own pricing cases, the ones its Android
// and iOS builds pass. Run: node --test 'demo-app/shop/*.test.mjs'
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { addressErrors, cardErrors, cardOutcome, money, price, product, Shop } from "./store.js";

const cases = JSON.parse(readFileSync(new URL("pricing-cases.json", import.meta.url), "utf8"));

for (const c of cases) {
  test(`pricing: ${c.name}`, () => {
    // The cases name a phone case by its label; the store keeps its id.
    const lines = c.cart.map((l) => ({
      ...l, variant: product(l.id).variants?.find((v) => v.label === l.variant)?.id ?? l.variant,
    }));
    const order = price(lines, {
      code: c.coupon, method: c.method, state: c.state, bugs: new Set(c.bugs), times: c.times,
    });
    for (const [field, expected] of Object.entries(c.expect)) {
      assert.equal(field === "coupon_error" ? order.refused : order[field], expected, field);
    }
  });
}

const memory = () => {
  const kept = new Map();
  return { getItem: (k) => kept.get(k) ?? null, setItem: (k, v) => kept.set(k, v) };
};

test("money is grouped, and a discount is negative", () => {
  assert.equal(money(123456), "$1,234.56");
  assert.equal(money(-640), "-$6.40");
});

test("an order empties the cart, spends WELCOME10, and is kept across visits", () => {
  const storage = memory();
  const shop = new Shop(storage);
  shop.add("mug", null, 1);
  shop.applyCode("welcome10");
  assert.equal(shop.codeMessage.text, "WELCOME10 applied: 10% off merchandise.");
  shop.place(shop.order("pickup", { state: "" }));
  const later = new Shop(storage);
  assert.equal(later.itemCount, 0);
  assert.equal(later.orders[0].number, "MS-000001");
  later.add("mug", null, 1);
  later.applyCode("WELCOME10");
  assert.equal(later.codeMessage.text, "That code has already been used.");
});

test("a code that no longer qualifies comes off and says why", () => {
  const shop = new Shop(memory());
  shop.add("mug", null, 2);
  shop.applyCode("MOBIUM5");
  shop.setQty("mug", 1);
  assert.equal(shop.code, null);
  assert.equal(shop.codeMessage.text, "Add $14.00 more to use this code.");
});

test("pickup needs only a name and an email", () => {
  const blank = { name: "", street: "", city: "", state: "", zip: "", email: "" };
  assert.deepEqual(Object.keys(addressErrors(blank, "pickup")), ["name", "email"]);
  assert.deepEqual(Object.keys(addressErrors(blank, "standard")), ["name", "street", "city", "state", "zip", "email"]);
});

test("a card is checked, and the test cards decline as named", () => {
  const card = { cardNumber: "4242 4242 4242 4242", cardExpiry: "12/29", cardCvc: "123", cardName: "Ada" };
  const now = new Date(2026, 5, 1);
  assert.deepEqual(cardErrors(card, now), {});
  assert.deepEqual(Object.keys(cardErrors({ ...card, cardNumber: "4242 4242 4242 4241" }, now)), ["cardNumber"]);
  assert.deepEqual(Object.keys(cardErrors({ ...card, cardExpiry: "05/26" }, now)), ["cardExpiry"]);
  assert.equal(cardOutcome("4000 0000 0000 0002"), "Your card was declined.");
  assert.equal(cardOutcome("4000 0000 0000 0002", new Set(["declined-succeeds"])), null);
});

// Paying: declined and wrong cards, and an order that is sent twice.
import { randomUUID } from "node:crypto";
import { expect, INVALID, test } from "./fixtures";
import { PURCHASE } from "./store-api";

const { card, address } = PURCHASE.input;
const KEY_REUSED = "That Idempotency-Key was used for a different order.";

for (const [number, why] of [["4000 0000 0000 0002", "Your card was declined."], ["4000 0000 0000 9995", "Insufficient funds."]]) {
  test(`a card refused with "${why}" places no order and keeps the cart`, async ({ readyToPay: api }) => {
    const key = randomUUID();
    const before = await (await api.cart()).json();
    await expect(await api.placeOrder({ ...card, number }, key)).toBeProblem(402, why);
    expect(await (await api.orders()).json()).toEqual({ orders: [] });
    expect(await (await api.cart()).json()).toEqual(before);
    await expect(await api.placeOrder(card, key)).toHaveStatus(201); // the key wasn't spent
  });
}

const WRONG: [string, object, Record<string, string>][] = [
  ["a mistyped number", { number: "4242 4242 4242 4241" }, { "card.number": "Enter a valid card number." }],
  ["a past expiry date", { expiry: "01/20" }, { "card.expiry": "Enter an expiry date that hasn't passed." }],
  ["month 13", { expiry: "13/40" }, { "card.expiry": "Enter an expiry date that hasn't passed." }],
  ["a two-digit security code", { cvc: "12" }, { "card.cvc": "Enter the 3-digit security code." }],
  ["no name", { name: "" }, { "card.name": "Enter the name on the card." }],
];
for (const [what, change, errors] of WRONG) {
  test(`a card with ${what} is refused`, async ({ readyToPay: api }) => {
    await expect(await api.placeOrder({ ...card, ...change })).toBeProblem(422, INVALID, errors);
    expect(await (await api.orders()).json()).toEqual({ orders: [] });
  });
}

test("an order needs items, then delivery", async ({ api }) => {
  await expect(await api.placeOrder(card)).toBeProblem(409, "The cart is empty.");
  await api.add({ product: "mug", quantity: 1 });
  await expect(await api.placeOrder(card)).toBeProblem(409, "Choose a delivery method and address first.");
});

test("delivery chosen for a gift card doesn't cover a mug added later", async ({ api }) => {
  await api.add({ product: "giftcard", variant: "25", quantity: 1, recipientEmail: "grace@example.com" });
  await expect(await api.deliver(undefined, { name: address.name, email: address.email })).toHaveStatus(200);
  await expect(await api.add({ product: "mug", quantity: 1 })).toHaveStatus(201);
  expect(await (await api.cart()).json()).toMatchObject({ delivery: null, amounts: null });
  await expect(await api.placeOrder(card)).toBeProblem(409, "Choose a delivery method and address first.");
});

test("an order sent again is placed once", async ({ readyToPay: api }) => {
  const key = randomUUID();
  const first = await api.placeOrder(card, key);
  await expect(first).toHaveStatus(201);
  const again = await api.placeOrder(card, key);
  await expect(again).toHaveStatus(201);
  expect(again.headers()["idempotency-replayed"]).toBe("true");
  expect(await again.json()).toEqual(await first.json());
  expect((await (await api.orders()).json()).orders).toHaveLength(1);
});

test("an order sent five times at once is placed once", async ({ readyToPay: api }) => {
  const key = randomUUID();
  const responses = await Promise.all(Array.from({ length: 5 }, () => api.placeOrder(card, key)));
  const ids = new Set<string>();
  for (const response of responses) {
    await expect(response).toHaveStatus(201);
    ids.add((await response.json()).id);
  }
  expect(ids.size).toBe(1);
  expect((await (await api.orders()).json()).orders).toHaveLength(1);
});

test("a key can't be used for a different order", async ({ readyToPay: api }) => {
  const key = randomUUID();
  await expect(await api.placeOrder(card, key)).toHaveStatus(201);
  await expect(await api.placeOrder({ ...card, name: "Grace Hopper" }, key)).toBeProblem(422, KEY_REUSED);
});

test("an order needs an Idempotency-Key", async ({ readyToPay: api }) => {
  await expect(await api.send("POST", "orders", { card })).toBeProblem(400, "Send an Idempotency-Key header.");
});

test("WELCOME10 works for one order, and order numbers count up", async ({ api }) => {
  for (const [code, number] of [["WELCOME10", "MS-000001"], ["SHIPFREE", "MS-000002"]]) {
    await api.add({ product: "mug", quantity: 1 });
    await expect(await api.applyCode(code)).toHaveStatus(200);
    await api.deliver("standard", address);
    expect((await (await api.placeOrder(card)).json()).number).toBe(number);
  }
  await api.add({ product: "mug", quantity: 1 });
  await expect(await api.applyCode("WELCOME10")).toBeProblem(422, INVALID, { code: "That code has already been used." });
  const { orders } = await (await api.orders()).json();
  expect(orders.map((o: { number: string }) => o.number)).toEqual(["MS-000002", "MS-000001"]); // newest first
});

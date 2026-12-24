// Who may do what: accounts, sessions, and one customer's data kept from another.
import { expect, INVALID, test } from "./fixtures";
import { PURCHASE } from "./store-api";

const NO_TOKEN = "Send a session token: Authorization: Bearer <token>.";
const BAD_TOKEN = "The session token is unknown or has expired.";

const PROTECTED = [
  ["GET", "cart"], ["POST", "cart/items"], ["PATCH", "cart/items/mug"], ["DELETE", "cart/items/mug"], ["POST", "cart/code"],
  ["DELETE", "cart/code"], ["PUT", "cart/delivery"], ["POST", "orders"], ["GET", "orders"], ["GET", "orders/1"], ["DELETE", "sessions/current"],
];
for (const [method, path] of PROTECTED) {
  test(`${method} /${path} needs a session`, async ({ guest }) => {
    const response = await guest.send(method, path);
    await expect(response).toBeProblem(401, NO_TOKEN);
    expect(response.headers()["www-authenticate"]).toBe('Bearer realm="morpho-market"');
    await expect(await guest.as("made-up-token").send(method, path)).toBeProblem(401, BAD_TOKEN);
  });
}

test("the catalog needs no session", async ({ guest }) => {
  await expect(await guest.products()).toHaveStatus(200);
});

test("a session ends when it expires", async ({ guest, customer }) => {
  const session = await (await guest.signIn(customer.email, customer.password, 1)).json();
  const shortLived = guest.as(session.token);
  await expect(await shortLived.cart()).toHaveStatus(200);
  await expect.poll(async () => (await shortLived.cart()).status(), { timeout: 5_000 }).toBe(401);
  expect(Date.now()).toBeGreaterThanOrEqual(Date.parse(session.expiresAt));
  await expect(await shortLived.cart()).toBeProblem(401, BAD_TOKEN);
  await expect(await customer.api.cart()).toHaveStatus(200); // the longer session is untouched
});

test("a session ends at sign-out", async ({ api }) => {
  await expect(await api.signOut()).toHaveStatus(204);
  await expect(await api.cart()).toBeProblem(401, BAD_TOKEN);
});

test("a wrong password and an unknown email get the same answer", async ({ guest, customer }) => {
  const wrong = "The email or the password is wrong.";
  await expect(await guest.signIn(customer.email, "not the password")).toBeProblem(401, wrong);
  await expect(await guest.signIn("nobody@example.com", customer.password)).toBeProblem(401, wrong);
});

test("an account answers with no password in it", async ({ guest }) => {
  const email = `Ada.${Date.now()}@Example.com`;
  const response = await guest.register(email, "correct horse battery");
  await expect(response).toHaveStatus(201);
  expect(await response.json()).toEqual({ id: expect.any(String), email: email.toLowerCase() });
});

test("an email can have one account", async ({ guest, customer }) => {
  await expect(await guest.register(customer.email.toUpperCase(), "another password")).toBeProblem(409, "That email already has an account.");
});

test("an account needs a valid email and a long enough password", async ({ guest }) => {
  await expect(await guest.register("ada", "short")).toBeProblem(422, INVALID, {
    email: "Enter a valid email address.", password: "Use at least 8 characters.",
  });
});

test("a customer can't see another's cart or orders", async ({ readyToPay, newCustomer }) => {
  const order = await (await readyToPay.placeOrder(PURCHASE.input.card)).json();
  await readyToPay.add({ product: "pins", quantity: 1 });
  const { api: other } = await newCustomer();
  // The same answer as an order that doesn't exist: it gives nothing away.
  await expect(await other.order(order.id)).toBeProblem(404, "There is no such order.");
  await expect(await other.order("no-such-order")).toBeProblem(404, "There is no such order.");
  expect(await (await other.orders()).json()).toEqual({ orders: [] });
  expect((await (await other.cart()).json()).items).toEqual([]);
});

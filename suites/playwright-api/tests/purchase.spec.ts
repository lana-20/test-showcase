// The purchase every suite makes, through the API: the same items, code, address
// and card from suites/common/purchase.json, and the same receipt to the cent.
import { epic, feature, step } from "allure-js-commons";
import { expect, test } from "./fixtures";
import { PURCHASE } from "./store-api";

const { input, expected } = PURCHASE;
const [tee, mug] = input.items;
/** "-$6.40" on the page is 640 in the API: cents, and a discount has no sign. */
const cents = (text: string) => Number(text.replace(/\D/g, ""));
const amounts = {
  currency: "USD", merchandise: cents(expected.summary.merchandise), discount: cents(expected.summary.discount),
  shipping: cents(expected.summary.shipping), tax: cents(expected.summary.tax), giftCards: 0, total: cents(expected.summary.total),
};
const items = [
  { key: "tee_M", product: "tee", variant: "M", name: "Logo Tee (M)", quantity: 2, unitPrice: 2400, recipientEmail: null },
  { key: "mug", product: "mug", variant: null, name: "Wait For It Mug", quantity: 1, unitPrice: 1600, recipientEmail: null },
];

test("two tees and a mug are bought with a discount code", async ({ api }) => {
  await epic("Morpho Market API");
  await feature("Purchase");

  await step("Given a signed-in customer has an empty cart", async () => {
    expect(await (await api.cart()).json()).toEqual({
      items: [], itemCount: 0, code: null, codeMessage: null, delivery: null, weightGrams: 0, amounts: null,
    });
  });
  await step("When 2 Logo Tees in size M are added to the cart", async () => {
    await expect(await api.add({ product: tee.product, variant: tee.size, quantity: tee.quantity })).toHaveStatus(201);
  });
  await step("And 1 Wait For It Mug is added to the cart", async () => {
    await expect(await api.add({ product: mug.product, quantity: mug.quantity })).toHaveStatus(201);
  });
  await step("Then the cart shows 3 items", async () => {
    expect(await (await api.cart()).json()).toMatchObject({ items, itemCount: expected.cartCount });
  });
  await step("When the code WELCOME10 is applied", async () => {
    const response = await api.applyCode(input.code);
    await expect(response).toHaveStatus(200);
    expect(await response.json()).toMatchObject({ code: input.code, codeMessage: expected.codeMessage });
  });
  const summary = await step("And standard delivery to the address is chosen", async () => {
    const response = await api.deliver(input.delivery, input.address);
    await expect(response).toHaveStatus(200);
    return response.json();
  });
  await step("Then every line of the order summary is right", () => {
    expect(summary.amounts).toEqual(amounts);
  });
  const order = await step("When the order is placed with the approved test card", async () => {
    const response = await api.placeOrder(input.card);
    await expect(response).toHaveStatus(201);
    const placed = await response.json();
    expect(response.headers().location).toBe(`/api/orders/${placed.id}`);
    return placed;
  });
  await step("Then the order is confirmed and the cart is empty", async () => {
    // The whole order, so a field that shouldn't be there, such as the card, fails here.
    expect(order).toEqual({
      id: expect.stringMatching(/^[0-9a-f-]{36}$/), number: expected.orderNumber,
      placedAt: expect.stringMatching(/^\d{4}-\d\d-\d\dT[\d:.]+Z$/), items, code: input.code,
      delivery: { method: input.delivery, address: input.address }, amounts,
    });
    expect(await (await api.cart()).json()).toMatchObject({ items: [], itemCount: 0, code: null, amounts: null });
  });
  await step("And the order is listed in Orders", async () => {
    expect(await (await api.orders()).json()).toEqual({ orders: [order] });
    expect(await (await api.order(order.id)).json()).toEqual(order);
  });
});

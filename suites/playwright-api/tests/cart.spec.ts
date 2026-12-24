// The catalog and the cart: what they show, and what the cart refuses.
import { expect, INVALID, test } from "./fixtures";
import { PURCHASE } from "./store-api";

test("a product shows its price, its stock and its variants", async ({ guest }) => {
  const { products } = await (await guest.products()).json();
  expect(products).toHaveLength(13);
  const tee = await (await guest.product("tee")).json();
  expect(products).toContainEqual(tee);
  const size = (id: string, price: number) => ({ id, label: id, price, inStock: true });
  expect(tee).toEqual({
    id: "tee", name: "Logo Tee", category: "apparel", description: "The morpho on soft cotton. XXL is $2.00 more.", price: 2400, inStock: true,
    variants: [size("XS", 2400), size("S", 2400), size("M", 2400), size("L", 2400), size("XL", 2400), size("XXL", 2600)],
  });
  await expect(await guest.product("sock-puppet")).toBeProblem(404, "There is no such product.");
});

const QUANTITY = { quantity: "Enter a whole number from 1 to 10." };
const REFUSED: [string, unknown, Record<string, string>][] = [
  ["no product", { quantity: 1 }, { product: "There is no such product." }],
  ["an unknown product", { product: "sock-puppet", quantity: 1 }, { product: "There is no such product." }],
  ["a tee with no size", { product: "tee", quantity: 1 }, { variant: "Choose one of: XS, S, M, L, XL, XXL." }],
  ["a size that isn't made", { product: "tee", variant: "XXXL", quantity: 1 }, { variant: "Choose one of: XS, S, M, L, XL, XXL." }],
  ["a mug with a size", { product: "mug", variant: "M", quantity: 1 }, { variant: "This product has no variants." }],
  ["no quantity", { product: "mug" }, QUANTITY],
  ["a quantity of 0", { product: "mug", quantity: 0 }, QUANTITY],
  ["a quantity of -1", { product: "mug", quantity: -1 }, QUANTITY],
  ["a quantity of 11", { product: "mug", quantity: 11 }, QUANTITY],
  ["half a mug", { product: "mug", quantity: 1.5 }, QUANTITY],
  ["a quantity sent as text", { product: "mug", quantity: "1" }, QUANTITY],
  ["a gift card for nobody", { product: "giftcard", variant: "25", quantity: 1 }, { recipientEmail: "Enter a valid email address." }],
];
for (const [what, item, errors] of REFUSED) {
  test(`the cart refuses ${what}`, async ({ api }) => {
    await expect(await api.send("POST", "cart/items", item)).toBeProblem(422, INVALID, errors);
    expect((await (await api.cart()).json()).items).toEqual([]);
  });
}

test("the cart refuses what is out of stock", async ({ api }) => {
  await expect(await api.add({ product: "beanie", quantity: 1 })).toBeProblem(409, "That item is out of stock.");
  await expect(await api.add({ product: "hoodie", variant: "XL", quantity: 1 })).toBeProblem(409, "That item is out of stock.");
  await expect(await api.add({ product: "hoodie", variant: "L", quantity: 1 })).toHaveStatus(201);
});

test("the cart holds at most 10 of an item, however they are added", async ({ api }) => {
  await expect(await api.add({ product: "mug", quantity: 6 })).toHaveStatus(201);
  await expect(await api.add({ product: "mug", quantity: 5 })).toBeProblem(409, "The cart holds at most 10 of an item.");
  const full = await (await api.add({ product: "mug", quantity: 4 })).json();
  expect(full).toMatchObject({ items: [{ key: "mug", quantity: 10 }], itemCount: 10 });
});

test("a quantity can be changed and an item removed", async ({ api }) => {
  await api.add({ product: "mug", quantity: 3 });
  await api.add({ product: "tee", variant: "M", quantity: 2 });
  expect((await (await api.setQuantity("mug", 1)).json()).itemCount).toBe(3);
  await expect(await api.setQuantity("mug", 0)).toBeProblem(422, INVALID, QUANTITY);
  expect(await (await api.remove("mug")).json()).toMatchObject({ items: [{ key: "tee_M", quantity: 2 }], itemCount: 2 });
  await expect(await api.remove("mug")).toBeProblem(404, "That item isn't in the cart.");
  await expect(await api.setQuantity("mug", 1)).toBeProblem(404, "That item isn't in the cart.");
});

test("a code applies once", async ({ api }) => {
  await api.add({ product: "tee", variant: "M", quantity: 2 });
  await expect(await api.applyCode("WELCOME10")).toHaveStatus(200);
  await expect(await api.applyCode("WELCOME10")).toBeProblem(422, INVALID, { code: "WELCOME10 is already applied." });
  await expect(await api.applyCode("SHIPFREE")).toBeProblem(422, INVALID, { code: "Remove WELCOME10 to use another code." });
  const cart = await (await api.deliver("pickup", PURCHASE.input.address)).json();
  expect(cart.amounts.discount).toBe(480);
  expect(await (await api.removeCode()).json()).toMatchObject({ code: null, amounts: { discount: 0 } });
});

test("each refused code says why", async ({ api }) => {
  await expect(await api.applyCode("WELCOME10")).toBeProblem(409, "The cart is empty.");
  await api.add({ product: "mug", quantity: 1 });
  await expect(await api.applyCode(" ")).toBeProblem(422, INVALID, { code: "Enter a code." });
  await expect(await api.applyCode("NOPE")).toBeProblem(422, INVALID, { code: "That code isn't valid." });
  await expect(await api.applyCode("EXPIRED20")).toBeProblem(422, INVALID, { code: "That code has expired." });
});

test("a code comes off when the cart stops qualifying", async ({ api }) => {
  await api.add({ product: "mug", quantity: 2 });
  await expect(await api.applyCode("MOBIUM5")).toHaveStatus(200);
  expect(await (await api.setQuantity("mug", 1)).json()).toMatchObject({ code: null, codeMessage: "Add $14.00 more to use this code." });
});

test("delivery needs a method and a whole address", async ({ api }) => {
  const { address } = PURCHASE.input;
  await expect(await api.deliver("standard", address)).toBeProblem(409, "The cart is empty.");
  await api.add({ product: "mug", quantity: 1 });
  await expect(await api.deliver("drone", address)).toBeProblem(422, INVALID, { method: "Choose one of: standard, express, pickup." });
  await expect(await api.deliver("standard", {})).toBeProblem(422, INVALID, {
    name: "Enter your name.", street: "Enter a street address.", city: "Enter a city.", state: "Choose a state.",
    zip: "Enter a 5-digit ZIP code.", email: "Enter a valid email address.",
  });
  for (const state of ["ZZ", "toString"]) { // the second is a name every JavaScript object has
    await expect(await api.deliver("standard", { ...address, state })).toBeProblem(422, INVALID, { state: "Choose a state." });
  }
  await expect(await api.deliver("pickup", { name: address.name, email: address.email })).toHaveStatus(200);
});

// What a shopper meets around the purchase, through a browser CLI. Every UI suite
// runs these tests: their names, steps, inputs and expected texts come from
// suites/common/store-cases.json.
import { epic, feature, step } from "allure-js-commons";
import { type CatalogPage, PURCHASE, STORE } from "../pages/store";
import { test } from "./fixtures";

const { input, expected, tests } = STORE;
const { item } = input;
const tag = `@${STORE.tag}`;

test.beforeEach(async ({ driver }) => {
  await epic(`${driver} CLI, no model`);
  await feature("Around the purchase");
});

/** Adds one mug, from the catalog, and opens the cart. */
async function addMug(catalog: CatalogPage) {
  const product = await catalog.openProduct(item.product, item.title);
  await product.addToCart();
  const cart = await product.viewCart();
  await cart.expectCartCount(1);
  return cart;
}

test(tests.unknownCode.test, { tag }, async ({ store }) => {
  const cart = await step("Given a mug is in the cart", async () => addMug(await store.open()));
  await step("When the code WELCOME99 is applied", () => cart.applyCode(input.unknownCode));
  await step("Then the store says the code isn't valid", () => cart.expectCodeMessage(expected.unknownCode));
  await step("And the total stays the same", () => cart.expectTotal(expected.itemTotal));
});

test(tests.declinedCard.test, { tag }, async ({ store }) => {
  let cart = await step("Given a mug is in the cart", async () => addMug(await store.open()));
  const review = await step("And checkout is filled in with a card that is declined", async () => {
    const checkout = await cart.checkout();
    await checkout.chooseDelivery(PURCHASE.input.delivery);
    await checkout.enterAddress(PURCHASE.input.address);
    return checkout.payWith(input.declinedCard);
  });
  await step("When the order is placed", async () => { await review.placeOrder(); });
  await step("Then the store says the card was declined", () => review.expectPaymentError(expected.declined));
  await step("And the mug is still in the cart", async () => {
    cart = await review.viewCart();
    await cart.expectQuantity(item.product, 1);
  });
});

test(tests.quantityLimit.test, { tag }, async ({ store }) => {
  const product = await step("Given the mug is open", async () => (await store.open()).openProduct(item.product, item.title));
  await step("When its quantity is raised to 10", () => product.raiseQuantity(input.maxQuantity));
  await step("Then it can't be raised further", () => product.expectNoMore());
  await step("When 10 are added to the cart", () => product.add());
  const cart = await step("Then the cart shows 10 items", async () => {
    const opened = await product.viewCart();
    await opened.expectCartCount(input.maxQuantity);
    return opened;
  });
  await step("And the cart can't raise it further", () => cart.expectNoMore(item.product));
});

test(tests.lastItemRemoved.test, { tag }, async ({ store }) => {
  const cart = await step("Given a mug is in the cart", async () => addMug(await store.open()));
  await step("When the mug is removed", () => cart.removeLast(item.product, item.title));
  await step("Then the cart says it is empty", async () => {
    await cart.expectEmpty(expected.emptyCart);
    await cart.expectCartCount(0);
  });
});

test(tests.codeUsedOnce.test, { tag }, async ({ store }) => {
  const confirmation = await step("Given an order was placed with the code WELCOME10", async () => {
    const first = await addMug(await store.open());
    await first.applyCode(input.onceCode);
    await first.expectCodeMessage(PURCHASE.expected.codeMessage);
    const checkout = await first.checkout();
    await checkout.chooseDelivery(PURCHASE.input.delivery);
    await checkout.enterAddress(PURCHASE.input.address);
    const placed = await (await checkout.payWith(PURCHASE.input.card)).placeOrder();
    await placed.expectNumber(PURCHASE.expected.orderNumber);
    return placed;
  });
  const cart = await step("And another mug is in the cart", async () => addMug(await confirmation.keepShopping()));
  await step("When the code WELCOME10 is applied", () => cart.applyCode(input.onceCode));
  await step("Then the store says the code was already used", () => cart.expectCodeMessage(expected.usedCode));
});

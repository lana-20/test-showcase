// What a shopper meets around the purchase, through Mobilewright's API. Every UI suite
// runs these tests: their names, steps, inputs and expected texts come from
// suites/common/store-cases.json.
import { epic, feature } from "allure-js-commons";
import { type CatalogScreen, PURCHASE, STORE } from "../screens/morphomarket";
import { test } from "./fixtures";

const { input, expected, tests } = STORE;
const { item } = input;
const tag = `@${STORE.tag}`;

test.beforeEach(async () => {
  await epic("Mobilewright on Android");
  await feature("Morpho Market: around the purchase");
});

async function openMug(catalog: CatalogScreen) {
  const product = await catalog.openProduct(item.product);
  await product.expectTitle(item.title);
  return product;
}

/** Adds one mug, from the catalog, and opens the cart. */
async function addMug(catalog: CatalogScreen) {
  const product = await openMug(catalog);
  await product.addToCart();
  const cart = await product.viewCart();
  await cart.expectCartCount(1);
  return cart;
}

test(tests.unknownCode.test, { tag }, async ({ store }) => {
  const cart = await test.step("Given a mug is in the cart", async () => addMug(await store.launchFresh()));
  await test.step("When the code WELCOME99 is applied", () => cart.applyCode(input.unknownCode));
  await test.step("Then the store says the code isn't valid", () => cart.expectCodeMessage(expected.unknownCode));
  await test.step("And the total stays the same", () => cart.expectTotal(expected.itemTotal));
});

test(tests.declinedCard.test, { tag }, async ({ store }) => {
  let cart = await test.step("Given a mug is in the cart", async () => addMug(await store.launchFresh()));
  const review = await test.step("And checkout is filled in with a card that is declined", async () => {
    const checkout = await cart.checkout();
    await checkout.chooseDelivery(PURCHASE.input.delivery);
    await checkout.enterAddress(PURCHASE.input.address);
    return checkout.payWith(input.declinedCard);
  });
  await test.step("When the order is placed", async () => { await review.placeOrder(); });
  await test.step("Then the store says the card was declined", () => review.expectPaymentError(expected.declined));
  await test.step("And the mug is still in the cart", async () => {
    cart = await review.viewCart();
    await cart.expectQuantity(item.product, 1);
  });
});

test(tests.quantityLimit.test, { tag }, async ({ store }) => {
  const product = await test.step("Given the mug is open", async () => openMug(await store.launchFresh()));
  await test.step("When its quantity is raised to 10", () => product.raiseQuantity(input.maxQuantity));
  await test.step("Then it can't be raised further", () => product.expectNoMore());
  await test.step("When 10 are added to the cart", () => product.add());
  const cart = await test.step("Then the cart shows 10 items", async () => {
    const opened = await product.viewCart();
    await opened.expectCartCount(input.maxQuantity);
    return opened;
  });
  await test.step("And the cart can't raise it further", () => cart.expectNoMore(item.product));
});

test(tests.lastItemRemoved.test, { tag }, async ({ store }) => {
  const cart = await test.step("Given a mug is in the cart", async () => addMug(await store.launchFresh()));
  await test.step("When the mug is removed", () => cart.removeLast(item.product));
  await test.step("Then the cart says it is empty", async () => {
    await cart.expectEmpty(expected.emptyCart);
    await cart.expectCartCount(0);
  });
});

test(tests.codeUsedOnce.test, { tag }, async ({ store }) => {
  const confirmation = await test.step("Given an order was placed with the code WELCOME10", async () => {
    const first = await addMug(await store.launchFresh());
    await first.applyCode(input.onceCode);
    await first.expectCodeMessage(PURCHASE.expected.codeMessage);
    const checkout = await first.checkout();
    await checkout.chooseDelivery(PURCHASE.input.delivery);
    await checkout.enterAddress(PURCHASE.input.address);
    const placed = await (await checkout.payWith(PURCHASE.input.card)).placeOrder();
    await placed.expectNumber(PURCHASE.expected.orderNumber);
    return placed;
  });
  const cart = await test.step("And another mug is in the cart", async () => addMug(await confirmation.keepShopping()));
  await test.step("When the code WELCOME10 is applied", () => cart.applyCode(input.onceCode));
  await test.step("Then the store says the code was already used", () => cart.expectCodeMessage(expected.usedCode));
});

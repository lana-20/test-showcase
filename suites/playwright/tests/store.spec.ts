// One store behavior per test, short enough that a failure names its cause.
// Every web suite runs these five and the purchase: their steps, inputs and
// expected texts come from suites/common/store.json.
import { epic, feature, step } from "allure-js-commons";
import { PURCHASE, STORE, type CatalogPage } from "../pages/store";
import { test } from "./fixtures";

const { search, refusedCode, removeLastItem, addressErrors, declinedCard } = STORE;
const { address, card, delivery } = PURCHASE.input;
const MUG = PURCHASE.input.items[1].title;

const cartWithAMug = (store: CatalogPage) => step("Given the cart is open with one mug in it", async () =>
  (await (await (await store.open()).openProduct(MUG)).addToCart()).viewCart());

test.beforeEach(async () => {
  await epic("Morpho Market web store");
  await feature("Store");
});

test(search.test, { tag: `@${search.tag}` }, async ({ store }) => {
  await step("Given the store is open and shows 13 items", async () => {
    await store.open();
    await store.expectResultCount(search.expected.all);
  });
  await step("When mug is searched for", async () => {
    await store.search(search.input.query);
  });
  await step("Then the catalog shows 1 item", async () => {
    await store.expectResultCount(search.expected.found);
  });
  await step("And the Wait For It Mug can be opened", async () => { await store.openProduct(MUG); });
});

test(refusedCode.test, { tag: `@${refusedCode.tag}` }, async ({ store }) => {
  const cart = await cartWithAMug(store);
  await step("When the code EXPIRED20 is applied", () => cart.applyCode(refusedCode.input.code));
  await step("Then the store says the code has expired", () => cart.expectCodeMessage(refusedCode.expected.codeMessage));
  await step("And nothing is taken off", () => cart.expectNoDiscount());
});

test(removeLastItem.test, { tag: `@${removeLastItem.tag}` }, async ({ store }) => {
  const cart = await cartWithAMug(store);
  await step("When the mug is taken off", async () => {
    await cart.takeOneOff(MUG);
  });
  await step("Then the store asks before removing it", async () => {
    await cart.expectQuestion(removeLastItem.expected.question);
  });
  await step("When the question is canceled", async () => {
    await cart.answer("Cancel");
  });
  await step("Then the cart still has one mug", async () => {
    await cart.expectQuantity("mug", 1);
  });
  await step("When the mug is taken off again and that is confirmed", async () => {
    await cart.takeOneOff(MUG);
    await cart.answer("Remove");
  });
  await step("Then the cart is empty", () => cart.expectEmpty());
});

test(addressErrors.test, { tag: `@${addressErrors.tag}` }, async ({ store }) => {
  const { input, expected } = addressErrors;
  const cart = await cartWithAMug(store);
  const checkout = await step("And standard delivery is chosen at checkout", async () => {
    const opened = await cart.checkout();
    await opened.chooseDelivery(delivery);
    return opened;
  });
  await step("When the address is submitted with only the ZIP 123", () => checkout.submitAddressWithOnlyZip(input.zip));
  await step("Then the form says what is wrong with the name, the state and the ZIP", async () => {
    await checkout.expectFieldError("name", expected.name);
    await checkout.expectFieldError("state", expected.state);
    await checkout.expectFieldError("zip", expected.zip);
  });
});

test(declinedCard.test, { tag: `@${declinedCard.tag}` }, async ({ store }) => {
  const cart = await cartWithAMug(store);
  const checkout = await step("And standard delivery is chosen at checkout", async () => {
    const opened = await cart.checkout();
    await opened.chooseDelivery(delivery);
    return opened;
  });
  await step("And the delivery address is entered", () => checkout.enterAddress(address));
  const review = await step("And the declined test card is entered", () =>
    checkout.payWith({ ...card, number: declinedCard.input.cardNumber }));
  await step("When the order is placed", async () => { await review.placeOrder(); });
  await step("Then the card is declined and the mug is still in the cart", async () => {
    await review.expectDeclined(declinedCard.expected.paymentError);
    await review.expectCartCount(1);
  });
  await step("And no order is listed in Orders", async () => { await (await review.openOrders()).expectNone(); });
});

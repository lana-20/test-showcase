// One store behavior per test, short enough that a failure names its cause.
// Every web suite runs these five and the purchase.
import { epic, feature } from "allure-js-commons";
import { PURCHASE, type CatalogPage } from "../pages/store";
import { test } from "./fixtures";

const MUG = "Wait For It Mug";
const cartWithAMug = async (store: CatalogPage) =>
  (await (await (await store.open()).openProduct(MUG)).addToCart()).viewCart();

test.beforeEach(async () => {
  await epic("Morpho Market web store");
  await feature("Store");
});

test("a search finds a product by part of its name", async ({ store }) => {
  await store.open();
  await store.expectResultCount("13 items");
  await store.search("mug");
  await store.expectResultCount("1 item");
  await store.openProduct(MUG);
});

test("a refused code says why and takes nothing off", async ({ store }) => {
  const cart = await cartWithAMug(store);
  await cart.applyCode("EXPIRED20");
  await cart.expectCodeMessage("That code has expired.");
  await cart.expectNoDiscount();
});

test("removing the last item asks first", async ({ store }) => {
  const cart = await cartWithAMug(store);
  await cart.takeOneOff(MUG);
  await cart.expectQuestion("Remove Wait For It Mug?");
  await cart.answer("Cancel");
  await cart.expectQuantity("mug", 1);
  await cart.takeOneOff(MUG);
  await cart.answer("Remove");
  await cart.expectEmpty();
});

test("the address form says what is missing", async ({ store }) => {
  const checkout = await (await cartWithAMug(store)).checkout();
  await checkout.chooseDelivery("standard");
  await checkout.submitAddressWithOnlyZip("123");
  await checkout.expectFieldError("name", "Enter your name.");
  await checkout.expectFieldError("state", "Choose a state.");
  await checkout.expectFieldError("zip", "Enter a 5-digit ZIP code.");
});

test("a declined card places no order", async ({ store }) => {
  const checkout = await (await cartWithAMug(store)).checkout();
  await checkout.chooseDelivery("standard");
  await checkout.enterAddress(PURCHASE.input.address);
  const review = await checkout.payWith({ ...PURCHASE.input.card, number: "4000 0000 0000 0002" });
  await review.placeOrder();
  await review.expectDeclined("Your card was declined.");
  await review.expectCartCount(1);
  await (await review.openOrders()).expectNone();
});

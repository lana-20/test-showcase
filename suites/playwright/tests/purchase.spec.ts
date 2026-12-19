// The purchase, end to end. Every suite runs this test: its steps, inputs and
// expected texts come from suites/common/purchase.json.
import { epic, feature, step } from "allure-js-commons";
import { PURCHASE } from "../pages/store";
import { test } from "./fixtures";

const { input: order, expected } = PURCHASE;
const [tee, mug] = order.items;

test(PURCHASE.test, { tag: `@${PURCHASE.tag}` }, async ({ store }) => {
  await epic("Morpho Market web store");
  await feature("Purchase");

  const catalog = await step("Open the store with an empty cart", () => store.open());
  let product = await step("Open the Logo Tee", () => catalog.openProduct(tee.title));
  await step("Choose size M and quantity 2, and add to the cart", async () => {
    await product.addToCart({ size: tee.size, quantity: tee.quantity });
  });
  await step("Go back to the catalog", async () => { await product.backToCatalog(); });
  product = await step("Open the Wait For It Mug", () => catalog.openProduct(mug.title));
  await step("Add one to the cart", async () => { await product.addToCart({ quantity: mug.quantity }); });
  const cart = await step("Open the cart and see 3 items", async () => {
    const opened = await product.viewCart();
    await opened.expectCartCount(expected.cartCount);
    return opened;
  });
  await step("Apply the code WELCOME10", async () => {
    await cart.applyCode(order.code);
    await cart.expectCodeMessage(expected.codeMessage);
  });
  const checkout = await step("Check out with standard delivery", async () => {
    const opened = await cart.checkout();
    await opened.chooseDelivery(order.delivery);
    return opened;
  });
  await step("Enter the delivery address", () => checkout.enterAddress(order.address));
  const review = await step("Pay with the approved test card", () => checkout.payWith(order.card));
  await step("Check every line of the order summary", () => review.expectSummary(expected.summary));
  const confirmation = await step("Place the order", () => review.placeOrder());
  await step("See the order confirmed and the cart empty", async () => {
    await confirmation.expectPlaced(expected.orderNumber, expected.total);
    await confirmation.expectCartCount(0);
  });
  await step("Find the order in Orders", async () => {
    await (await confirmation.openOrders()).expectOnly(expected.orderNumber);
  });
});

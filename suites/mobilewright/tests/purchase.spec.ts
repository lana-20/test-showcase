// The purchase, end to end, through Mobilewright's API. Every suite runs
// this test: its steps, inputs and expected texts come from
// suites/common/purchase.json.
import { epic, feature } from "allure-js-commons";
import { PURCHASE } from "../screens/morphomarket";
import { test } from "./fixtures";

const { input: order, expected } = PURCHASE;
const [tee, mug] = order.items;

test(PURCHASE.test, { tag: `@${PURCHASE.tag}` }, async ({ store }) => {
  await epic("Mobilewright on Android");
  await feature("Morpho Market: purchase");

  const catalog = await test.step("Open the store with an empty cart", () => store.launchFresh());
  let product = await test.step("Open the Logo Tee", async () => {
    const page = await catalog.openProduct(tee.product);
    await page.expectTitle(tee.title);
    return page;
  });
  await test.step("Choose size M and quantity 2, and add to the cart", async () => {
    await product.addToCart({ size: tee.size, quantity: tee.quantity });
  });
  await test.step("Go back to the catalog", async () => { await product.backToCatalog(); });
  product = await test.step("Open the Wait For It Mug", async () => {
    const page = await catalog.openProduct(mug.product);
    await page.expectTitle(mug.title);
    return page;
  });
  await test.step("Add one to the cart", async () => { await product.addToCart({ quantity: mug.quantity }); });
  const cart = await test.step("Open the cart and see 3 items", async () => {
    const opened = await product.viewCart();
    await opened.expectCartCount(expected.cartCount);
    return opened;
  });
  await test.step("Apply the code WELCOME10", async () => {
    await cart.applyCode(order.code);
    await cart.expectCodeMessage(expected.codeMessage);
  });
  const checkout = await test.step("Check out with standard delivery", async () => {
    const opened = await cart.checkout();
    await opened.chooseDelivery(order.delivery);
    return opened;
  });
  await test.step("Enter the delivery address", () => checkout.enterAddress(order.address));
  const review = await test.step("Pay with the approved test card", () => checkout.payWith(order.card));
  await test.step("Check every line of the order summary", () => review.expectSummary(expected.summary));
  const confirmation = await test.step("Place the order", () => review.placeOrder());
  await test.step("See the order confirmed and the cart empty", async () => {
    await confirmation.expectPlaced(expected.orderNumber, expected.total);
    await confirmation.expectCartCount(0);
  });
  await test.step("Find the order in Orders", async () => {
    await (await confirmation.openOrders()).expectOnly(expected.orderNumber);
  });
});

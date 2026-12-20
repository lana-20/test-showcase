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

  const catalog = await test.step("Given the store is open with an empty cart", () => store.launchFresh());
  let product = await test.step("When the Logo Tee is opened", async () => {
    const page = await catalog.openProduct(tee.product);
    await page.expectTitle(tee.title);
    return page;
  });
  await test.step("And 2 in size M are added to the cart", async () => {
    await product.addToCart({ size: tee.size, quantity: tee.quantity });
  });
  await test.step("And the catalog is opened again", async () => { await product.backToCatalog(); });
  product = await test.step("And the Wait For It Mug is opened", async () => {
    const page = await catalog.openProduct(mug.product);
    await page.expectTitle(mug.title);
    return page;
  });
  await test.step("And 1 is added to the cart", async () => { await product.addToCart({ quantity: mug.quantity }); });
  const cart = await test.step("Then the cart shows 3 items", async () => {
    const opened = await product.viewCart();
    await opened.expectCartCount(expected.cartCount);
    return opened;
  });
  await test.step("When the code WELCOME10 is applied", async () => {
    await cart.applyCode(order.code);
    await cart.expectCodeMessage(expected.codeMessage);
  });
  const checkout = await test.step("And standard delivery is chosen at checkout", async () => {
    const opened = await cart.checkout();
    await opened.chooseDelivery(order.delivery);
    return opened;
  });
  await test.step("And the delivery address is entered", () => checkout.enterAddress(order.address));
  const review = await test.step("And the approved test card is entered", () => checkout.payWith(order.card));
  await test.step("Then every line of the order summary is right", () => review.expectSummary(expected.summary));
  const confirmation = await test.step("When the order is placed", () => review.placeOrder());
  await test.step("Then the order is confirmed and the cart is empty", async () => {
    await confirmation.expectPlaced(expected.orderNumber, expected.total);
    await confirmation.expectCartCount(0);
  });
  await test.step("And the order is listed in Orders", async () => {
    await (await confirmation.openOrders()).expectOnly(expected.orderNumber);
  });
});

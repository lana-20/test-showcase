// The purchase, end to end, through a browser CLI: the commands a coding agent
// would type, run by the test code itself, with no model involved. Every suite
// runs this test: its steps, inputs and expected texts come from
// suites/common/purchase.json. BROWSER_CLI names the CLI (ci/run-playwright-cli.sh,
// ci/run-vibium-cli.sh).
import { epic, feature, step } from "allure-js-commons";
import { PURCHASE } from "../pages/store";
import { test } from "./fixtures";

const { input: order, expected } = PURCHASE;
const [tee, mug] = order.items;

test(PURCHASE.test, { tag: `@${PURCHASE.tag}` }, async ({ store, driver }) => {
  await epic(`${driver} CLI, no model`);
  await feature("Purchase");

  const catalog = await step("Given the store is open with an empty cart", () => store.open());
  let product = await step("When the Logo Tee is opened", () => catalog.openProduct(tee.product, tee.title));
  await step("And 2 in size M are added to the cart", async () => {
    await product.addToCart({ size: tee.size, quantity: tee.quantity });
  });
  await step("And the catalog is opened again", async () => { await product.backToCatalog(); });
  product = await step("And the Wait For It Mug is opened", () => catalog.openProduct(mug.product, mug.title));
  await step("And 1 is added to the cart", async () => { await product.addToCart({ quantity: mug.quantity }); });
  const cart = await step("Then the cart shows 3 items", async () => {
    const opened = await product.viewCart();
    await opened.expectCartCount(expected.cartCount);
    return opened;
  });
  await step("When the code WELCOME10 is applied", async () => {
    await cart.applyCode(order.code);
    await cart.expectCodeMessage(expected.codeMessage);
  });
  const checkout = await step("And standard delivery is chosen at checkout", async () => {
    const opened = await cart.checkout();
    await opened.chooseDelivery(order.delivery);
    return opened;
  });
  await step("And the delivery address is entered", () => checkout.enterAddress(order.address));
  const review = await step("And the approved test card is entered", () => checkout.payWith(order.card));
  await step("Then every line of the order summary is right", () => review.expectSummary(expected.summary));
  const confirmation = await step("When the order is placed", () => review.placeOrder());
  await step("Then the order is confirmed and the cart is empty", async () => {
    await confirmation.expectPlaced(expected.orderNumber, expected.total);
    await confirmation.expectCartCount(0);
  });
  await step("And the order is listed in Orders", async () => {
    await (await confirmation.openOrders()).expectOnly(expected.orderNumber);
  });
});

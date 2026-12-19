// The store tests every web suite runs, through two browser CLIs,
// playwright-cli and the vibium CLI: the commands a coding agent would type,
// run by the test code itself, with no model involved. Each CLI is its own
// suite: BROWSER_CLI names the one to run (ci/run-playwright-cli.sh,
// ci/run-vibium-cli.sh).
//
// The purchase's steps, inputs and expected texts come from
// suites/common/purchase.json. A test with a `bug` runs a second time, with
// that bug planted in the store. There it must fail, at the check the bug
// breaks, so the check is shown to be able to fail.
//
// Atomic: the browserSession fixture starts this test's own CLI session before
// the test and quits it after; tests run in parallel.
import { epic, feature, parameter, step, story } from "allure-js-commons";
import type { DriverId } from "../lib/session";
import { storeUrl, type Bug } from "../lib/store";
import { CatalogPage, PURCHASE } from "../pages/store";
import { expect, test } from "./fixtures";

const { input: order, expected } = PURCHASE;
const [tee, mug] = order.items;

type StoreTest = {
  title: string;
  tag?: string;
  /** A planted bug, and the check it must break. */
  bug?: { id: Bug; caughtBy: RegExp };
  run(store: CatalogPage, url: string): Promise<void>;
};

const STORE_TESTS: StoreTest[] = [
  {
    title: PURCHASE.test,
    tag: `@${PURCHASE.tag}`,
    bug: { id: "tax-before-discount", caughtBy: /sumTax/ },
    async run(store, url) {
      const catalog = await step("Open the store with an empty cart", () => store.open(url));
      let product = await step("Open the Logo Tee", () => catalog.openProduct(tee.product, tee.title));
      await step("Choose size M and quantity 2, and add to the cart", async () => {
        await product.addToCart({ size: tee.size, quantity: tee.quantity });
      });
      await step("Go back to the catalog", async () => { await product.backToCatalog(); });
      product = await step("Open the Wait For It Mug", () => catalog.openProduct(mug.product, mug.title));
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
        await opened.chooseDelivery("standard");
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
    },
  },
  {
    title: "a search finds a product by part of its name",
    async run(store, url) {
      await store.open(url);
      await store.expectResultCount("13 items");
      await store.search("mug");
      await store.expectResultCount("1 item");
      await store.openProduct(mug.product, mug.title);
    },
  },
  {
    title: "a refused code says why and takes nothing off",
    bug: { id: "expired-accepted", caughtBy: /codeMessage/ },
    async run(store, url) {
      const cart = await cartWithAMug(store, url);
      await cart.applyCode("EXPIRED20");
      await cart.expectCodeMessage("That code has expired.");
      await cart.expectNoDiscount();
    },
  },
  {
    title: "removing the last item asks first",
    bug: { id: "stale-badge", caughtBy: /Cart link/ },
    async run(store, url) {
      const cart = await cartWithAMug(store, url);
      await cart.takeOneOff(mug.product, mug.title);
      await cart.expectQuestion("Remove Wait For It Mug?");
      await cart.answer("Cancel");
      await cart.expectQuantity("mug", 1);
      await cart.takeOneOff(mug.product, mug.title);
      await cart.answer("Remove");
      await cart.expectEmpty();
    },
  },
  {
    title: "the address form says what is missing",
    async run(store, url) {
      const checkout = await (await cartWithAMug(store, url)).checkout();
      await checkout.chooseDelivery("standard");
      await checkout.submitAddressWithOnlyZip("123");
      await checkout.expectFieldError("name", "Enter your name.");
      await checkout.expectFieldError("state", "Choose a state.");
      await checkout.expectFieldError("zip", "Enter a 5-digit ZIP code.");
    },
  },
  {
    title: "a declined card places no order",
    bug: { id: "declined-succeeds", caughtBy: /paymentError/ },
    async run(store, url) {
      const checkout = await (await cartWithAMug(store, url)).checkout();
      await checkout.chooseDelivery("standard");
      await checkout.enterAddress(order.address);
      const review = await checkout.payWith({ ...order.card, number: "4000 0000 0000 0002" });
      await review.placeOrder();
      await review.expectDeclined("Your card was declined.");
      await review.expectCartCount(1);
      await (await review.openOrders()).expectNone();
    },
  },
];

async function cartWithAMug(store: CatalogPage, url: string) {
  return (await (await (await store.open(url)).openProduct(mug.product, mug.title)).addToCart()).viewCart();
}

const ALL_DRIVERS: DriverId[] = ["playwright-cli", "vibium"];
const only = process.env.BROWSER_CLI as DriverId | undefined;
if (only && !ALL_DRIVERS.includes(only)) throw new Error(`BROWSER_CLI must be one of ${ALL_DRIVERS.join(", ")}, not ${only}`);

for (const driver of only ? [only] : ALL_DRIVERS) {
  test.describe(() => {
    test.use({ driver });

    const label = async (group: string, title: string) => {
      await epic(`${driver} CLI, no model`);
      await feature(`${group} · ${driver}`);
      await story(title);
      await parameter("driver", driver);
    };

    for (const { title, tag, bug, run } of STORE_TESTS) {
      test(`${driver} · ${title}`, { tag }, async ({ browserSession }) => {
        await label("Morpho Market store", title);
        await run(new CatalogPage(browserSession), storeUrl());
      });

      if (!bug) continue;
      test(`${driver} · ${title} · catches the planted bug ${bug.id}`, async ({ browserSession }) => {
        await label("Planted bugs", title);
        await parameter("bug", bug.id);
        const error = await run(new CatalogPage(browserSession), storeUrl(bug.id)).then(() => null, (e: Error) => e);
        expect(error, "the planted bug went unnoticed").not.toBeNull();
        expect(error!.message, "it failed at the check the bug breaks").toMatch(bug.caughtBy);
      });
    }
  });
}

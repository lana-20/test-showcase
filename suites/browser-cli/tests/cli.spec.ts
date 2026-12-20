// The store tests every web suite runs, through two browser CLIs,
// playwright-cli and the vibium CLI: the commands a coding agent would type,
// run by the test code itself, with no model involved. Each CLI is its own
// suite: BROWSER_CLI names the one to run (ci/run-playwright-cli.sh,
// ci/run-vibium-cli.sh).
//
// The steps, inputs and expected texts come from suites/common: purchase.json
// and store.json. A test with a `bug` runs a second time, with
// that bug planted in the store. There it must fail, at the check the bug
// breaks, so the check is shown to be able to fail.
//
// Atomic: the browserSession fixture starts this test's own CLI session before
// the test and quits it after; tests run in parallel.
import { epic, feature, parameter, step, story } from "allure-js-commons";
import type { DriverId } from "../lib/session";
import { storeUrl, type Bug } from "../lib/store";
import { CatalogPage, PURCHASE, STORE, type CartPage } from "../pages/store";
import { expect, test } from "./fixtures";

const { input: order, expected } = PURCHASE;
const [tee, mug] = order.items;
const { search, refusedCode, removeLastItem, addressErrors, declinedCard } = STORE;

type StoreTest = {
  title: string;
  tag: string;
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
      const catalog = await step("Given the store is open with an empty cart", () => store.open(url));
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
      const checkout = await checkOut(cart);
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
    },
  },
  {
    title: search.test,
    tag: `@${search.tag}`,
    async run(store, url) {
      await step("Given the store is open and shows 13 items", async () => {
        await store.open(url);
        await store.expectResultCount(search.expected.all);
      });
      await step("When mug is searched for", async () => {
        await store.search(search.input.query);
      });
      await step("Then the catalog shows 1 item", async () => {
        await store.expectResultCount(search.expected.found);
      });
      await step("And the Wait For It Mug can be opened", async () => { await store.openProduct(mug.product, mug.title); });
    },
  },
  {
    title: refusedCode.test,
    tag: `@${refusedCode.tag}`,
    bug: { id: "expired-accepted", caughtBy: /codeMessage/ },
    async run(store, url) {
      const cart = await cartWithAMug(store, url);
      await step("When the code EXPIRED20 is applied", () => cart.applyCode(refusedCode.input.code));
      await step("Then the store says the code has expired", () => cart.expectCodeMessage(refusedCode.expected.codeMessage));
      await step("And nothing is taken off", () => cart.expectNoDiscount());
    },
  },
  {
    title: removeLastItem.test,
    tag: `@${removeLastItem.tag}`,
    bug: { id: "stale-badge", caughtBy: /Cart link/ },
    async run(store, url) {
      const cart = await cartWithAMug(store, url);
      await step("When the mug is taken off", async () => {
        await cart.takeOneOff(mug.product, mug.title);
      });
      await step("Then the store asks before removing it", async () => {
        await cart.expectQuestion(removeLastItem.expected.question);
      });
      await step("When the question is canceled", async () => {
        await cart.answer("Cancel");
      });
      await step("Then the cart still has one mug", async () => {
        await cart.expectQuantity(mug.product, 1);
      });
      await step("When the mug is taken off again and that is confirmed", async () => {
        await cart.takeOneOff(mug.product, mug.title);
        await cart.answer("Remove");
      });
      await step("Then the cart is empty", () => cart.expectEmpty());
    },
  },
  {
    title: addressErrors.test,
    tag: `@${addressErrors.tag}`,
    async run(store, url) {
      const { input, expected: errors } = addressErrors;
      const checkout = await checkOut(await cartWithAMug(store, url));
      await step("When the address is submitted with only the ZIP 123", () => checkout.submitAddressWithOnlyZip(input.zip));
      await step("Then the form says what is wrong with the name, the state and the ZIP", async () => {
        await checkout.expectFieldError("name", errors.name);
        await checkout.expectFieldError("state", errors.state);
        await checkout.expectFieldError("zip", errors.zip);
      });
    },
  },
  {
    title: declinedCard.test,
    tag: `@${declinedCard.tag}`,
    bug: { id: "declined-succeeds", caughtBy: /paymentError/ },
    async run(store, url) {
      const checkout = await checkOut(await cartWithAMug(store, url));
      await step("And the delivery address is entered", () => checkout.enterAddress(order.address));
      const review = await step("And the declined test card is entered", () =>
        checkout.payWith({ ...order.card, number: declinedCard.input.cardNumber }));
      await step("When the order is placed", async () => { await review.placeOrder(); });
      await step("Then the card is declined and the mug is still in the cart", async () => {
        await review.expectDeclined(declinedCard.expected.paymentError);
        await review.expectCartCount(1);
      });
      await step("And no order is listed in Orders", async () => { await (await review.openOrders()).expectNone(); });
    },
  },
];

function cartWithAMug(store: CatalogPage, url: string) {
  return step("Given the cart is open with one mug in it", async () =>
    (await (await (await store.open(url)).openProduct(mug.product, mug.title)).addToCart()).viewCart());
}

function checkOut(cart: CartPage) {
  return step("And standard delivery is chosen at checkout", async () => {
    const opened = await cart.checkout();
    await opened.chooseDelivery("standard");
    return opened;
  });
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

// One store behavior per test, short enough that a failure names its cause:
// their steps, inputs and expected texts come from suites/common/store.json.
// Then what Mobilewright itself promises a test.
import { epic, feature } from "allure-js-commons";
import { PURCHASE, STORE, type CatalogScreen } from "../screens/morphomarket";
import { expect, test } from "./fixtures";

const { belowTheFold, refusedCode, removeLastItem, addressErrors } = STORE;
const MUG = PURCHASE.input.items[1].product;

const cartWithAMug = (store: CatalogScreen) => test.step("Given the cart is open with one mug in it", async () =>
  (await (await (await store.launchFresh()).openProduct(MUG)).addToCart()).viewCart());

test.describe("Store", () => {
  test.beforeEach(async () => {
    await epic("Mobilewright on Android");
    await feature("Morpho Market: store");
  });

  test(belowTheFold.test, { tag: `@${belowTheFold.tag}` }, async ({ store }) => {
    const catalog = await test.step("Given the store is open with an empty cart", () => store.launchFresh());
    const product = await test.step("When the CHALLENGES Sticker Pack is opened from below the fold", () =>
      catalog.openProduct(belowTheFold.input.product));
    await test.step("Then its page shows its name", () => product.expectTitle(belowTheFold.expected.title));
  });

  test(refusedCode.test, { tag: `@${refusedCode.tag}` }, async ({ store }) => {
    const cart = await cartWithAMug(store);
    await test.step("When the code EXPIRED20 is applied", () => cart.applyCode(refusedCode.input.code));
    await test.step("Then the store says the code has expired", () =>
      cart.expectCodeMessage(refusedCode.expected.codeMessage));
    await test.step("And nothing is taken off", () => cart.expectNoDiscount());
  });

  test(removeLastItem.test, { tag: `@${removeLastItem.tag}` }, async ({ store }) => {
    const cart = await cartWithAMug(store);
    await test.step("When the mug is taken off", () => cart.takeOneOff(MUG));
    await test.step("Then the store asks before removing it", () =>
      cart.expectQuestion(removeLastItem.expected.question));
    await test.step("When the question is canceled", () => cart.answer("Cancel"));
    await test.step("Then the cart still has one mug", () => cart.expectQuantity(MUG, 1));
    await test.step("When the mug is taken off again and that is confirmed", async () => {
      await cart.takeOneOff(MUG);
      await cart.answer("Remove");
    });
    await test.step("Then the cart is empty", () => cart.expectEmpty());
  });

  test(addressErrors.test, { tag: `@${addressErrors.tag}` }, async ({ store }) => {
    const { input, expected } = addressErrors;
    const cart = await cartWithAMug(store);
    const checkout = await test.step("And standard delivery is chosen at checkout", async () => {
      const opened = await cart.checkout();
      await opened.chooseDelivery(PURCHASE.input.delivery);
      return opened;
    });
    await test.step("When the address is submitted with only the ZIP 123", () =>
      checkout.submitAddressWithOnlyZip(input.zip));
    await test.step("Then the form says what is wrong with the name, the state and the ZIP", async () => {
      await checkout.expectFieldError("name", expected.name);
      await checkout.expectFieldError("state", expected.state);
      await checkout.expectFieldError("zip", expected.zip);
    });
  });
});

test.describe("Mobilewright client", () => {
  test.beforeEach(async () => {
    await epic("Mobilewright on Android");
    await feature("Mobilewright client");
  });

  test("the catalog lists the products", async ({ catalog }) => {
    await catalog.expectProducts("tee", "hoodie"); // the first row
  });

  test("a missing element is refused", async ({ catalog }) => {
    await expect(catalog.tapMissingButton()).rejects.toThrow(/no matching element found/);
  });

  test("a screenshot is a PNG", async ({ catalog }, testInfo) => {
    const png = await catalog.screenshot();
    expect(png.subarray(0, 8).toString("hex")).toBe("89504e470d0a1a0a");
    await testInfo.attach("catalog", { body: png, contentType: "image/png" });
  });
});

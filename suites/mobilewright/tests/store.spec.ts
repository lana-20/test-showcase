// One store behavior per test, short enough that a failure names its cause;
// then what Mobilewright itself promises a test.
import { epic, feature } from "allure-js-commons";
import type { CatalogScreen } from "../screens/morphomarket";
import { expect, test } from "./fixtures";

const cartWithAMug = async (catalog: CatalogScreen) =>
  (await (await catalog.openProduct("mug")).addToCart()).viewCart();

test.describe("Store", () => {
  test.beforeEach(async () => {
    await epic("Mobilewright on Android");
    await feature("Morpho Market: store");
  });

  test("a product below the fold is scrolled to", async ({ catalog }) => {
    await (await catalog.openProduct("stickers")).expectTitle("CHALLENGES Sticker Pack");
  });

  test("a refused code says why and takes nothing off", async ({ catalog }) => {
    const cart = await cartWithAMug(catalog);
    await cart.applyCode("EXPIRED20");
    await cart.expectCodeMessage("That code has expired.");
    await cart.expectNoDiscount();
  });

  test("removing the last item asks first", async ({ catalog }) => {
    const cart = await cartWithAMug(catalog);
    await cart.takeOneOff("mug");
    await cart.expectQuestion("Remove Wait For It Mug?");
    await cart.answer("Cancel");
    await cart.expectQuantity("mug", 1);
    await cart.takeOneOff("mug");
    await cart.answer("Remove");
    await cart.expectEmpty();
  });

  test("the address form says what is missing", async ({ catalog }) => {
    const checkout = await (await cartWithAMug(catalog)).checkout();
    await checkout.chooseDelivery("standard");
    await checkout.submitAddressWithOnlyZip("123");
    await checkout.expectFieldError("name", "Enter your name.");
    await checkout.expectFieldError("state", "Choose a state.");
    await checkout.expectFieldError("zip", "Enter a 5-digit ZIP code.");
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

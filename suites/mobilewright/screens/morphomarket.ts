// Screen objects for Morpho Market, the store under test. They own every
// locator, so the tests read as a shopper's steps. Mobilewright waits for an
// element to be there and enabled before it acts, and every expect waits until
// the app shows exactly that text.
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { expect, test } from "@mobilewright/test";
import type { Device, Screen as DeviceScreen } from "@mobilewright/core";

export const PACKAGE = "dev.mobium.shop";

export type Address = { name: string; street: string; city: string; state: string; zip: string; email: string };
export type Card = { number: string; expiry: string; cvc: string; name: string };
type Item = { product: string; title: string; size?: string; quantity: number };

const adb = (...command: string[]) => execFileSync(
  "adb", ["-s", process.env.ANDROID_SERIAL ?? "emulator-5554", "shell", ...command], { encoding: "utf8" });

/** The purchase every suite makes: its steps, inputs and expected texts. */
export const PURCHASE: {
  test: string;
  tag: string;
  steps: string[];
  input: { items: Item[]; code: string; delivery: string; address: Address; card: Card };
  expected: {
    cartCount: number; codeMessage: string; orderNumber: string; total: string;
    summary: Record<"merchandise" | "discount" | "shipping" | "tax" | "total", string>;
  };
} = JSON.parse(readFileSync(join(__dirname, "../../common/purchase.json"), "utf8"));

/** The five tests around the purchase. */
export const STORE: {
  tag: string;
  input: { item: { product: string; title: string }; unknownCode: string; onceCode: string; declinedCard: Card; maxQuantity: number };
  expected: Record<"unknownCode" | "itemTotal" | "declined" | "emptyCart" | "usedCode", string>;
  tests: Record<"unknownCode" | "declinedCard" | "quantityLimit" | "lastItemRemoved" | "codeUsedOnce", { test: string; steps: string[] }>;
} = JSON.parse(readFileSync(join(__dirname, "../../common/store-cases.json"), "utf8"));

class Screen {
  constructor(protected readonly screen: DeviceScreen, protected readonly device: Device) {}

  protected el(testId: string) { return this.screen.getByTestId(testId); }

  /** Typing goes to the field that has the focus, so wait until that is this one. */
  protected async fillField(testId: string, text: string) {
    await this.el(testId).tap();
    await expect(this.el(testId)).toBeFocused();
    await this.el(testId).fill(text);
  }

  /** The keyboard slides away for about half a second, and until then a tap on
   *  what it covered lands on a key instead. */
  protected async waitKeyboardGone() {
    await expect.poll(() => adb("dumpsys", "window", "InputMethod"), { message: "the keyboard is gone" })
      .not.toContain("isOnScreen=true");
  }

  protected async expectText(testId: string, text: string, timeout?: number) {
    await expect(this.el(testId)).toHaveText(text, timeout ? { timeout } : undefined);
  }

  /** The Cart tab says its count in its label, as a screen reader reads it. */
  async expectCartCount(count: number) {
    await expect(this.screen.getByLabel(`Cart, ${count} item${count === 1 ? "" : "s"}`)).toBeVisible();
  }

  async viewCart() {
    // The tab, not the notice's View cart: the notice leaves after a moment.
    await this.el("tab_cart").tap();
    await expect(this.el("cartList")).toBeVisible();
    return new CartScreen(this.screen, this.device);
  }

  async openOrders() {
    await this.el("tab_orders").tap();
    return new OrdersScreen(this.screen, this.device);
  }
}

export class CatalogScreen extends Screen {
  /** The store as a fresh install shows it: empty cart, no orders, no code used. */
  async launchFresh() {
    await test.step("Launch Morpho Market with its data cleared", async () => {
      // Mobilewright has no call that clears an app's data, so adb does it.
      adb("pm", "clear", PACKAGE);
      await this.device.launchApp(PACKAGE);
    });
    return this.waitShown();
  }

  async waitShown() {
    await expect(this.el("catalogList")).toBeVisible();
    return this;
  }

  /** Open a product by its id, scrolling the catalog to it. */
  async openProduct(product: string) {
    await this.el(`product_${product}`).scrollIntoViewIfNeeded();
    await this.el(`product_${product}`).tap();
    return new ProductScreen(this.screen, this.device);
  }
}

export class ProductScreen extends Screen {
  async expectTitle(title: string) { await this.expectText("productTitle", title); }

  async addToCart({ size, quantity = 1 }: { size?: string; quantity?: number } = {}) {
    if (size) await this.el(`size_${size}`).tap();
    await this.raiseQuantity(quantity);
    await this.add();
    return this;
  }

  /** From 1, which a product opens with. */
  async raiseQuantity(to: number) {
    for (let i = 1; i < to; i++) await this.el("qtyPlus").tap();
    await this.expectText("qtyValue", String(to));
  }

  async expectNoMore() { await expect(this.el("qtyPlus")).toBeDisabled(); }

  async add() {
    await this.el("addToCart").tap();
    await expect(this.el("addedNotice")).toBeVisible();
  }

  async backToCatalog() {
    await this.el("backBtn").tap();
    return new CatalogScreen(this.screen, this.device).waitShown();
  }
}

export class CartScreen extends Screen {
  /** Apply closes the keyboard, which covers Checkout. */
  async applyCode(code: string) {
    await this.fillField("codeField", code);
    await this.el("applyCode").tap();
    await this.waitKeyboardGone();
  }

  async expectCodeMessage(message: string) { await this.expectText("codeMessage", message); }

  async expectTotal(amount: string) { await this.expectText("sumTotal", amount); }

  async expectQuantity(product: string, quantity: number) { await this.expectText(`lineQty_${product}`, String(quantity)); }

  async expectNoMore(product: string) { await expect(this.el(`linePlus_${product}`)).toBeDisabled(); }

  /** Taking one from a line of one asks first. */
  async removeLast(product: string) {
    await this.el(`lineMinus_${product}`).tap();
    await this.el("removeConfirm").tap();
  }

  async expectEmpty(message: string) { await this.expectText("emptyCart", message); }

  async checkout() {
    await this.el("checkoutBtn").tap();
    return new CheckoutScreens(this.screen, this.device);
  }
}

/** Delivery, then the address, then payment. */
export class CheckoutScreens extends Screen {
  async chooseDelivery(method: string) {
    await this.el(`ship_${method}`).tap();
    await this.el("continueDelivery").tap();
  }

  async enterAddress(to: Address) {
    await this.fill({ name: to.name, street: to.street, city: to.city });
    await this.el("statePicker").tap();
    await this.el(`state_${to.state}`).tap();
    await this.fill({ zip: to.zip, email: to.email });
    await this.continue();
  }

  async payWith(card: Card) {
    await this.fill({ cardNumber: card.number, cardExpiry: card.expiry, cardCvc: card.cvc, cardName: card.name });
    await this.hideKeyboard();
    await this.el("continuePayment").tap();
    await expect(this.el("placeOrder")).toBeVisible();
    return new ReviewScreen(this.screen, this.device);
  }

  private async fill(fields: Record<string, string>) {
    for (const [name, text] of Object.entries(fields)) await this.fillField(`field_${name}`, text);
  }

  private async continue() {
    await this.hideKeyboard();
    await this.el("continueBtn").tap();
  }

  /** The keyboard covers the button under a long form, so Back puts it away first. */
  private async hideKeyboard() {
    await this.screen.pressButton("BACK");
    await this.waitKeyboardGone();
  }
}

export class ReviewScreen extends Screen {
  async expectSummary(amounts: typeof PURCHASE.expected.summary) {
    await this.expectText("sumMerch", amounts.merchandise);
    await this.expectText("sumDiscount", amounts.discount);
    await this.expectText("sumShipping", amounts.shipping);
    await this.expectText("sumTax", amounts.tax);
    await this.expectText("sumTotal", amounts.total);
  }

  async expectPaymentError(message: string) { await this.expectText("paymentError", message); }

  async placeOrder() {
    await this.el("placeOrder").tap();
    return new ConfirmationScreen(this.screen, this.device);
  }
}

export class ConfirmationScreen extends Screen {
  async expectPlaced(number: string, total: string) {
    await this.expectNumber(number);
    await this.expectText("confirmTotal", total);
  }

  /** Placing takes a moment: wait, never sleep. */
  async expectNumber(number: string) { await this.expectText("orderNumber", `Order ${number} placed`, 20_000); }

  async keepShopping() {
    await this.el("keepShopping").tap();
    return new CatalogScreen(this.screen, this.device).waitShown();
  }
}

export class OrdersScreen extends Screen {
  async expectOnly(number: string) {
    await this.expectText("orderCount", "1 order");
    await expect(this.el(`order_${number}`)).toBeVisible();
  }
}

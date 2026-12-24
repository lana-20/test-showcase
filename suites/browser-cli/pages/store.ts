// Page objects for Morpho Market, the web store, driven through a browser CLI.
// They own every element (by role and accessible name for playwright-cli, by
// CSS for the vibium CLI) and every command; the tests read as a shopper's steps.
//
// No sleeps: every check is expect.poll, which reads the page again until the
// value matches or the timeout ends.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { expect } from "@playwright/test";
import { step } from "allure-js-commons";
import type { BrowserSession, Target } from "../lib/session";
import { STORE_URL } from "../lib/store";

export type Address = { name: string; street: string; city: string; state: string; zip: string; email: string };
export type Card = { number: string; expiry: string; cvc: string; name: string };
type Item = { product: string; title: string; size?: string; quantity: number };

/** The purchase every suite makes: its steps, inputs and expected texts. */
export const PURCHASE: {
  test: string;
  tag: string;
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

const el = (testId: string, role: string, name: string, prefix = false): Target =>
  ({ role, name, css: `[data-testid="${testId}"]`, prefix });

abstract class Page {
  constructor(protected readonly cli: BrowserSession) {}

  /** Reads a value of the element, `e` in the expression, until it is the expected one. */
  private async expectValue<T>(what: string, css: string, expression: string, expected: T) {
    const read = `((e) => ${expression})(document.querySelector('${css}')) ?? null`;
    await step(`${what} is ${JSON.stringify(expected)}`, async () => {
      await expect.poll(() => this.cli.read<T>(read), { message: what, timeout: 10_000 }).toEqual(expected);
    });
  }

  protected async expectText(testId: string, text: string) {
    await this.expectValue(testId, `[data-testid="${testId}"]`, "e?.textContent.trim()", text);
  }

  protected async expectVisible(testId: string, visible = true) {
    await this.expectValue(`${testId} visible`, `[data-testid="${testId}"]`, "!!e && e.getClientRects().length > 0", visible);
  }

  /** The Cart link says its count in its name, as a screen reader reads it. */
  async expectCartCount(count: number) {
    await this.expectValue("Cart link", '[data-testid="tab_cart"]', 'e?.getAttribute("aria-label")',
      `Cart, ${count} item${count === 1 ? "" : "s"}`);
  }

  protected async expectDisabled(testId: string) {
    await this.expectValue(`${testId} disabled`, `[data-testid="${testId}"]`, "e?.disabled", true);
  }

  async viewCart() {
    await this.cli.click(el("tab_cart", "link", "Cart, ", true));
    await this.expectVisible("cartList");
    return new CartPage(this.cli);
  }

  async openOrders() {
    await this.cli.click(el("tab_orders", "link", "Orders"));
    return new OrdersPage(this.cli);
  }
}

export class CatalogPage extends Page {
  /** The store as a new browser sees it: empty cart, no orders, no code used. */
  async open() {
    await step("Open Morpho Market", () => this.cli.goto(STORE_URL));
    return this.waitShown();
  }

  async waitShown() {
    await this.expectVisible("catalogList");
    return this;
  }

  async openProduct(product: string, title: string) {
    return step(`Open ${title}`, async () => {
      await this.cli.click(el(`product_${product}`, "link", title, true));
      await this.expectText("productTitle", title);
      return new ProductPage(this.cli);
    });
  }
}

export class ProductPage extends Page {
  async addToCart({ size, quantity = 1 }: { size?: string; quantity?: number } = {}) {
    await step(`Add ${quantity} to the cart${size ? `, size ${size}` : ""}`, async () => {
      if (size) await this.cli.click(el(`size_${size}`, "button", size));
      await this.raiseQuantity(quantity);
      await this.add();
    });
    return this;
  }

  /** From 1, which a product opens with. */
  async raiseQuantity(to: number) {
    for (let i = 1; i < to; i++) await this.cli.click(el("qtyPlus", "button", "One more"));
    await this.expectText("qtyValue", String(to));
  }

  async expectNoMore() { await this.expectDisabled("qtyPlus"); }

  async add() {
    await this.cli.click(el("addToCart", "button", "Add to cart"));
    await this.expectVisible("addedNotice");
  }

  async backToCatalog() {
    await this.cli.click(el("backBtn", "link", "Back"));
    return new CatalogPage(this.cli).waitShown();
  }
}

export class CartPage extends Page {
  async applyCode(code: string) {
    await step(`Apply the code ${code}`, async () => {
      await this.cli.fill(el("codeField", "textbox", "Discount code"), code);
      await this.cli.click(el("applyCode", "button", "Apply"));
    });
  }

  async expectCodeMessage(message: string) { await this.expectText("codeMessage", message); }

  async expectTotal(amount: string) { await this.expectText("sumTotal", amount); }

  async expectQuantity(product: string, quantity: number) { await this.expectText(`lineQty_${product}`, String(quantity)); }

  async expectNoMore(product: string) { await this.expectDisabled(`linePlus_${product}`); }

  /** Taking one from a line of one asks first. */
  async removeLast(product: string, title: string) {
    await step(`Remove ${title}`, async () => {
      await this.cli.click(el(`lineMinus_${product}`, "button", `One fewer ${title}`));
      await this.cli.click(el("removeConfirm", "button", "Remove"));
    });
  }

  async expectEmpty(message: string) {
    await this.expectText("emptyCart", message);
    await this.expectVisible("emptyCart");
  }

  async checkout() {
    await this.cli.click(el("checkoutBtn", "button", "Checkout"));
    return new CheckoutPages(this.cli);
  }
}

/** Delivery, then the address, then payment. */
export class CheckoutPages extends Page {
  private static readonly fields = {
    name: "Full name", street: "Street address", city: "City", zip: "ZIP code", email: "Email for the receipt",
    cardNumber: "Card number", cardExpiry: "Expiry (MM/YY)", cardCvc: "Security code", cardName: "Name on card",
  };

  async chooseDelivery(method: string) {
    await step(`Delivery: ${method}`, async () => {
      await this.cli.click(el(`ship_${method}`, "radio", method === "standard" ? "Standard, " : "Express, ", true));
      await this.cli.click(el("continueDelivery", "button", "Continue"));
    });
  }

  async enterAddress({ name, street, city, state, zip, email }: Address) {
    await step(`Ship to ${name}, ${city}, ${state}`, async () => {
      await this.fill({ name, street, city });
      await this.cli.choose(el("statePicker", "combobox", "State"), state);
      await this.fill({ zip, email });
      await this.continue();
    });
  }

  async payWith(card: Card) {
    return step(`Pay with the card ending ${card.number.slice(-4)}`, async () => {
      await this.fill({ cardNumber: card.number, cardExpiry: card.expiry, cardCvc: card.cvc, cardName: card.name });
      await this.cli.click(el("continuePayment", "button", "Review order"));
      await this.expectVisible("placeOrder");
      return new ReviewPage(this.cli);
    });
  }

  private async fill(values: Partial<Record<keyof typeof CheckoutPages.fields, string>>) {
    for (const [name, text] of Object.entries(values)) {
      await this.cli.fill(el(`field_${name}`, "textbox", CheckoutPages.fields[name as keyof typeof CheckoutPages.fields]), text);
    }
  }

  private async continue() { await this.cli.click(el("continueBtn", "button", "Continue")); }
}

export class ReviewPage extends Page {
  async expectSummary(amounts: typeof PURCHASE.expected.summary) {
    await this.expectText("sumMerch", amounts.merchandise);
    await this.expectText("sumDiscount", amounts.discount);
    await this.expectText("sumShipping", amounts.shipping);
    await this.expectText("sumTax", amounts.tax);
    await this.expectText("sumTotal", amounts.total);
  }

  async expectPaymentError(message: string) {
    await this.expectText("paymentError", message);
    await this.expectVisible("paymentError");
  }

  async placeOrder() {
    await this.cli.click(el("placeOrder", "button", "Place order"));
    return new ConfirmationPage(this.cli);
  }
}

export class ConfirmationPage extends Page {
  async expectPlaced(number: string, total: string) {
    await this.expectNumber(number);
    await this.expectText("confirmTotal", total);
  }

  async expectNumber(number: string) { await this.expectText("orderNumber", `Order ${number} placed`); }

  async keepShopping() {
    await this.cli.click(el("keepShopping", "link", "Keep shopping"));
    return new CatalogPage(this.cli).waitShown();
  }
}

export class OrdersPage extends Page {
  async expectOnly(number: string) {
    await this.expectText("orderCount", "1 order");
    await this.expectVisible(`order_${number}`);
  }
}

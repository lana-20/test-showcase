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

type SharedTest = { test: string; tag: string; input: Record<string, string>; expected: Record<string, string> };

/** The five shorter tests every web suite runs: their names, tags, inputs and expected texts. */
export const STORE: Record<"search" | "refusedCode" | "removeLastItem" | "addressErrors" | "declinedCard", SharedTest> =
  JSON.parse(readFileSync(join(__dirname, "../../common/store.json"), "utf8")).tests;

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

  protected async expectDisabled(testId: string) {
    await this.expectValue(`${testId} disabled`, `[data-testid="${testId}"]`, "e?.disabled", true);
  }

  protected async expectQuestionText(question: string) {
    await this.expectValue("Question", "dialog[open] h2", "e?.textContent", question);
  }

  /** The Cart link says its count in its name, as a screen reader reads it. */
  async expectCartCount(count: number) {
    await this.expectValue("Cart link", '[data-testid="tab_cart"]', 'e?.getAttribute("aria-label")',
      `Cart, ${count} item${count === 1 ? "" : "s"}`);
  }

  async openOrders() {
    await this.cli.click(el("tab_orders", "link", "Orders"));
    return new OrdersPage(this.cli);
  }
}

export class CatalogPage extends Page {
  /** The store as a new browser sees it: empty cart, no orders, no code used. */
  async open(url: string) {
    await step("Open Morpho Market", () => this.cli.goto(url));
    return this.waitShown();
  }

  async waitShown() {
    await this.expectVisible("catalogList");
    return this;
  }

  async search(text: string) { await this.cli.fill(el("searchField", "searchbox", "Search"), text); }
  async expectResultCount(text: string) { await this.expectText("resultCount", text); }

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
      for (let i = 1; i < quantity; i++) await this.cli.click(el("qtyPlus", "button", "One more"));
      await this.expectText("qtyValue", String(quantity));
      await this.cli.click(el("addToCart", "button", "Add to cart"));
      await this.expectVisible("addedNotice");
    });
    return this;
  }

  async backToCatalog() {
    await this.cli.click(el("backBtn", "link", "Back"));
    return new CatalogPage(this.cli).waitShown();
  }

  async viewCart() {
    await this.cli.click(el("tab_cart", "link", "Cart, ", true));
    await this.expectVisible("cartList");
    return new CartPage(this.cli);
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
  async expectNoDiscount() { await this.expectVisible("sumDiscount", false); }

  /** Press the line's minus; at one left, the store asks first. */
  async takeOneOff(product: string, title: string) {
    await this.cli.click(el(`lineMinus_${product}`, "button", `One fewer ${title}`));
  }

  async expectQuestion(question: string) { await this.expectQuestionText(question); }
  async answer(button: "Cancel" | "Remove") {
    await this.cli.click(el(button === "Cancel" ? "removeCancel" : "removeConfirm", "button", button));
  }

  async expectQuantity(product: string, quantity: number) { await this.expectText(`lineQty_${product}`, String(quantity)); }

  async expectEmpty() {
    await this.expectVisible("emptyCart");
    await this.expectDisabled("checkoutBtn");
    await this.expectCartCount(0);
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

  async chooseDelivery(method: "standard" | "express") {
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

  async submitAddressWithOnlyZip(zip: string) {
    await step(`Continue with only the ZIP code ${zip}`, async () => {
      await this.fill({ zip });
      await this.continue();
    });
  }

  async expectFieldError(field: string, message: string) { await this.expectText(`error_${field}`, message); }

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

  async placeOrder() {
    await this.cli.click(el("placeOrder", "button", "Place order"));
    return new ConfirmationPage(this.cli);
  }

  async expectDeclined(message: string) { await this.expectText("paymentError", message); }
}

export class ConfirmationPage extends Page {
  async expectPlaced(number: string, total: string) {
    await this.expectText("orderNumber", `Order ${number} placed`);
    await this.expectText("confirmTotal", total);
  }
}

export class OrdersPage extends Page {
  async expectOnly(number: string) {
    await this.expectText("orderCount", "1 order");
    await this.expectVisible(`order_${number}`);
  }

  async expectNone() { await this.expectVisible("noOrders"); }
}

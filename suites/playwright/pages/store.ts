// Page objects for Morpho Market, the web store under test. They own every
// locator, so the tests read as a shopper's steps. Elements are found by role
// and accessible name where they have one, and by test ID for the amounts.
// Playwright waits for an element before it acts, and every expect waits until
// the page shows exactly that text.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { expect, type Page as BrowserPage } from "@playwright/test";
import { step } from "allure-js-commons";

export type Address = { name: string; street: string; city: string; state: string; zip: string; email: string };
export type Card = { number: string; expiry: string; cvc: string; name: string };
type Item = { product: string; title: string; size?: string; quantity: number };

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

type SharedTest = { test: string; tag: string; input: Record<string, string>; expected: Record<string, string> };

/** The five shorter tests every web suite runs: their names, tags, inputs and expected texts. */
export const STORE: Record<"search" | "refusedCode" | "removeLastItem" | "addressErrors" | "declinedCard", SharedTest> =
  JSON.parse(readFileSync(join(__dirname, "../../common/store.json"), "utf8")).tests;

abstract class Page {
  constructor(protected readonly page: BrowserPage) {}

  protected button(name: string) { return this.page.getByRole("button", { name, exact: true }); }
  protected async expectText(testId: string, text: string) {
    await expect(this.page.getByTestId(testId)).toHaveText(text);
  }

  /** The Cart link says its count in its name, as a screen reader reads it. */
  async expectCartCount(count: number) {
    await expect(this.page.getByTestId("tab_cart")).toHaveAccessibleName(`Cart, ${count} item${count === 1 ? "" : "s"}`);
  }

  async openOrders() {
    await this.page.getByRole("link", { name: "Orders", exact: true }).click();
    return new OrdersPage(this.page);
  }
}

export class CatalogPage extends Page {
  /** The store as a new browser sees it: empty cart, no orders, no code used.
   *  SHOP_BUGS plants bugs by name (demo-app/shop/store.js), to see the tests fail. */
  async open() {
    const bugs = process.env.SHOP_BUGS;
    await step("Open Morpho Market", () => this.page.goto(`shop/index.html${bugs ? `?bugs=${bugs}` : ""}`));
    return this.waitShown();
  }

  async waitShown() {
    await expect(this.page.getByTestId("catalogList")).toBeVisible();
    return this;
  }

  async search(text: string) { await this.page.getByRole("searchbox", { name: "Search" }).fill(text); }
  async expectResultCount(text: string) { await this.expectText("resultCount", text); }

  async openProduct(title: string) {
    return step(`Open ${title}`, async () => {
      await this.page.getByRole("link", { name: title }).click();
      await this.expectText("productTitle", title);
      return new ProductPage(this.page);
    });
  }
}

export class ProductPage extends Page {
  async addToCart({ size, quantity = 1 }: { size?: string; quantity?: number } = {}) {
    await step(`Add ${quantity} to the cart${size ? `, size ${size}` : ""}`, async () => {
      if (size) await this.button(size).click();
      for (let i = 1; i < quantity; i++) await this.button("One more").click();
      await this.expectText("qtyValue", String(quantity));
      await this.button("Add to cart").click();
      await expect(this.page.getByTestId("addedNotice")).toBeVisible();
    });
    return this;
  }

  async backToCatalog() {
    await this.page.getByRole("link", { name: "Back" }).click();
    return new CatalogPage(this.page).waitShown();
  }

  async viewCart() {
    await this.page.getByRole("link", { name: /^Cart, / }).click();
    await expect(this.page.getByTestId("cartList")).toBeVisible();
    return new CartPage(this.page);
  }
}

export class CartPage extends Page {
  async applyCode(code: string) {
    await step(`Apply the code ${code}`, async () => {
      await this.page.getByLabel("Discount code").fill(code);
      await this.button("Apply").click();
    });
  }

  async expectCodeMessage(message: string) { await this.expectText("codeMessage", message); }
  async expectNoDiscount() { await expect(this.page.getByTestId("sumDiscount")).toBeHidden(); }

  /** Press the line's minus; at one left, the store asks first. */
  async takeOneOff(title: string) { await this.button(`One fewer ${title}`).click(); }
  async expectQuestion(question: string) { await expect(this.page.getByRole("dialog", { name: question })).toBeVisible(); }
  async answer(button: "Cancel" | "Remove") { await this.page.getByRole("dialog").getByRole("button", { name: button }).click(); }
  async expectQuantity(product: string, quantity: number) { await this.expectText(`lineQty_${product}`, String(quantity)); }

  async expectEmpty() {
    await expect(this.page.getByTestId("emptyCart")).toBeVisible();
    await expect(this.button("Checkout")).toBeDisabled();
    await this.expectCartCount(0);
  }

  async checkout() {
    await this.button("Checkout").click();
    return new CheckoutPages(this.page);
  }
}

/** Delivery, then the address, then payment. */
export class CheckoutPages extends Page {
  async chooseDelivery(method: string) {
    await step(`Delivery: ${method}`, async () => {
      await this.page.getByRole("radio", { name: new RegExp(`^${method}`, "i") }).check();
      await this.button("Continue").click();
    });
  }

  async enterAddress(to: Address) {
    await step(`Ship to ${to.name}, ${to.city}, ${to.state}`, async () => {
      await this.fill({ "Full name": to.name, "Street address": to.street, "City": to.city });
      await this.page.getByRole("combobox", { name: "State", exact: true }).selectOption(to.state);
      await this.fill({ "ZIP code": to.zip, "Email for the receipt": to.email });
      await this.button("Continue").click();
    });
  }

  async submitAddressWithOnlyZip(zip: string) {
    await step(`Continue with only the ZIP code ${zip}`, async () => {
      await this.fill({ "ZIP code": zip });
      await this.button("Continue").click();
    });
  }

  async expectFieldError(field: string, message: string) { await this.expectText(`error_${field}`, message); }

  async payWith(card: Card) {
    return step(`Pay with the card ending ${card.number.slice(-4)}`, async () => {
      await this.fill({
        "Card number": card.number, "Expiry (MM/YY)": card.expiry, "Security code": card.cvc, "Name on card": card.name,
      });
      await this.button("Review order").click();
      await expect(this.button("Place order")).toBeVisible();
      return new ReviewPage(this.page);
    });
  }

  private async fill(fields: Record<string, string>) {
    for (const [label, text] of Object.entries(fields)) await this.page.getByLabel(label, { exact: true }).fill(text);
  }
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
    await this.button("Place order").click();
    return new ConfirmationPage(this.page);
  }

  async expectDeclined(message: string) { await expect(this.page.getByRole("alert")).toHaveText(message); }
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
    await expect(this.page.getByTestId(`order_${number}`)).toBeVisible();
  }

  async expectNone() { await expect(this.page.getByTestId("noOrders")).toBeVisible(); }
}

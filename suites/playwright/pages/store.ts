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

/** The tests around the purchase, the suite's second shard. */
export const STORE: {
  tag: string;
  input: { item: { product: string; title: string }; unknownCode: string; onceCode: string; declinedCard: Card; maxQuantity: number };
  expected: Record<"unknownCode" | "itemTotal" | "declined" | "emptyCart" | "usedCode", string>;
  tests: Record<"unknownCode" | "declinedCard" | "quantityLimit" | "lastItemRemoved" | "codeUsedOnce", { test: string; steps: string[] }>;
} = JSON.parse(readFileSync(join(__dirname, "../../common/store-cases.json"), "utf8"));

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

  async viewCart() {
    await this.page.getByRole("link", { name: /^Cart, / }).click();
    await expect(this.page.getByTestId("cartList")).toBeVisible();
    return new CartPage(this.page);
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
      await this.raiseQuantity(quantity);
      await this.add();
    });
    return this;
  }

  /** From 1, which a product opens with. */
  async raiseQuantity(to: number) {
    for (let i = 1; i < to; i++) await this.button("One more").click();
    await this.expectText("qtyValue", String(to));
  }

  async expectNoMore() { await expect(this.button("One more")).toBeDisabled(); }

  async add() {
    await this.button("Add to cart").click();
    await expect(this.page.getByTestId("addedNotice")).toBeVisible();
  }

  async backToCatalog() {
    await this.page.getByRole("link", { name: "Back" }).click();
    return new CatalogPage(this.page).waitShown();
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

  async expectTotal(amount: string) { await this.expectText("sumTotal", amount); }

  async expectQuantity(title: string, quantity: number) {
    await expect(this.line(title).getByRole("status")).toHaveText(String(quantity));
  }

  async expectNoMore(title: string) {
    await expect(this.line(title).getByRole("button", { name: `One more ${title}` })).toBeDisabled();
  }

  /** Taking one from a line of one asks first. */
  async removeLast(title: string) {
    await step(`Remove ${title}`, async () => {
      await this.line(title).getByRole("button", { name: `One fewer ${title}` }).click();
      await this.page.getByRole("dialog", { name: `Remove ${title}?` }).getByRole("button", { name: "Remove" }).click();
    });
  }

  async expectEmpty(message: string) {
    await this.expectText("emptyCart", message);
    await expect(this.page.getByTestId("emptyCart")).toBeVisible();
  }

  private line(title: string) { return this.page.getByRole("group", { name: `Quantity of ${title}`, exact: true }); }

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

  async expectPaymentError(message: string) { await expect(this.page.getByRole("alert")).toHaveText(message); }

  async placeOrder() {
    await this.button("Place order").click();
    return new ConfirmationPage(this.page);
  }
}

export class ConfirmationPage extends Page {
  async expectPlaced(number: string, total: string) {
    await this.expectNumber(number);
    await this.expectText("confirmTotal", total);
  }

  async expectNumber(number: string) { await this.expectText("orderNumber", `Order ${number} placed`); }

  async keepShopping() {
    await this.page.getByRole("link", { name: "Keep shopping" }).click();
    return new CatalogPage(this.page).waitShown();
  }
}

export class OrdersPage extends Page {
  async expectOnly(number: string) {
    await this.expectText("orderCount", "1 order");
    await expect(this.page.getByTestId(`order_${number}`)).toBeVisible();
  }
}

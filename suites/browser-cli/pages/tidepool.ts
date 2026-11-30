// Page objects for the Tidepool demo app, driven through a browser CLI. They
// own every element (by role and accessible name for playwright-cli, by CSS
// for the vibium CLI) and every command; the tests read as user steps.
//
// No sleeps: every check is expect.poll, which reads the page again until the
// value matches or the timeout ends, so the app's random delays need no wait.
import { expect } from "@playwright/test";
import { step } from "allure-js-commons";
import type { BrowserSession, Target } from "../lib/session";

export const DEMO_USER = { username: "demo", password: "tide-pass" };

const el = (role: string, name: string, css: string): Target => ({ role, name, css });
const text = (testid: string) => `document.querySelector('[data-testid=${testid}]')?.textContent?.trim() ?? null`;

abstract class Page {
  constructor(protected readonly cli: BrowserSession, protected readonly baseUrl: string) {}

  /** Polls a value in the page until it equals `expected`. */
  protected async expectValue<T>(what: string, expression: string, expected: T) {
    await step(`${what} is ${JSON.stringify(expected)}`, async () => {
      await expect.poll(() => this.cli.read<T>(expression), { message: what, timeout: 10_000 }).toEqual(expected);
    });
  }
}

export class LoginPage extends Page {
  static readonly username = el("textbox", "Username", "#username");
  static readonly password = el("textbox", "Password", "#password");
  static readonly signIn = el("button", "Sign in", "[data-testid=sign-in]");

  async open(path = "index.html") {
    await step(`Open ${path}`, () => this.cli.goto(this.baseUrl + path));
    return this;
  }

  async signInAs(username: string, password: string) {
    await step(`Sign in as "${username}"`, async () => {
      await this.cli.fill(LoginPage.username, username);
      await this.cli.fill(LoginPage.password, password);
      await this.cli.click(LoginPage.signIn);
    });
  }
}

export class BoardPage extends Page {
  static readonly newTask = el("textbox", "New task", "#new-task");

  async waitLoaded() {
    await this.expectValue("Greeting", text("greeting"), "Signed in as demo");
    return this;
  }

  async add(...titles: string[]) {
    for (const title of titles) {
      await step(`Add task "${title}"`, async () => {
        await this.cli.fill(BoardPage.newTask, title);
        await this.cli.press(BoardPage.newTask, "Enter");
      });
    }
  }

  async expectError(message: string) {
    await this.expectValue("Task error", text("task-error"), message);
  }

  async expectTaskCount(n: number) {
    await this.expectValue("Task count", "document.querySelectorAll('[data-testid=task]').length", n);
  }
}

export class CatalogPage extends Page {
  static readonly search = el("searchbox", "Search devices", "#search");
  static readonly reserve = el("button", "Reserve devices", "[data-testid=checkout]");
  static addToCart = (device: string) => el("button", `Add ${device} to cart`, `[aria-label="Add ${device} to cart"]`);

  async waitLoaded() {
    await this.expectValue("Device count", "document.querySelectorAll('[data-testid=result]').length", 6);
    return this;
  }

  async searchFor(query: string) {
    await step(`Search for "${query}"`, () => this.cli.fill(CatalogPage.search, query));
  }

  async addToCart(...devices: string[]) {
    for (const d of devices) await step(`Add ${d} to the cart`, () => this.cli.click(CatalogPage.addToCart(d)));
  }

  async reserveDevices() {
    await step("Reserve the devices in the cart", () => this.cli.click(CatalogPage.reserve));
  }

  async expectStatus(status: string) { await this.expectValue("Status line", text("status"), status); }
  async expectConfirmation(message: string) { await this.expectValue("Confirmation", text("confirmation"), message); }
  async expectCartCount(n: string) { await this.expectValue("Cart count", text("cart-count"), n); }

  async expectResults(names: string[]) {
    await this.expectValue("Results",
      "[...document.querySelectorAll('[data-testid=result] span')].map(e => e.textContent)", names);
  }
}

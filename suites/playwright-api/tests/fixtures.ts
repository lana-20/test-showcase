import { randomUUID } from "node:crypto";
import { isDeepStrictEqual } from "node:util";
import { test as base, expect as baseExpect, type APIResponse } from "@playwright/test";
import { PURCHASE, StoreApi } from "./store-api";

type Customer = { email: string; password: string; api: StoreApi };
type Fixtures = {
  /** The API with nobody signed in. */
  guest: StoreApi;
  /** Registers and signs in a new customer. */
  newCustomer: () => Promise<Customer>;
  customer: Customer;
  /** The API as a new customer, whose cart is empty. */
  api: StoreApi;
  /** The API as a new customer with one mug in the cart and delivery chosen. */
  readyToPay: StoreApi;
};

export const test = base.extend<Fixtures>({
  guest: async ({ request }, use) => use(new StoreApi(request)),
  newCustomer: async ({ guest }, use) => use(async () => {
    const email = `${randomUUID()}@example.com`;
    const password = "correct horse battery";
    await expect(await guest.register(email, password)).toHaveStatus(201);
    const signedIn = await guest.signIn(email, password);
    await expect(signedIn).toHaveStatus(201);
    return { email, password, api: guest.as((await signedIn.json()).token) };
  }),
  customer: async ({ newCustomer }, use) => use(await newCustomer()),
  api: async ({ customer }, use) => use(customer.api),
  readyToPay: async ({ api }, use) => {
    await expect(await api.add({ product: "mug", quantity: 1 })).toHaveStatus(201);
    await expect(await api.deliver("standard", PURCHASE.input.address)).toHaveStatus(200);
    await use(api);
  },
});

const TITLES: Record<number, string> = {
  400: "Bad request", 401: "Not signed in", 402: "Payment declined", 404: "Not found", 405: "Method not allowed",
  409: "Conflict", 413: "Body too large", 415: "Unsupported media type", 422: "Invalid data",
};

export const expect = baseExpect.extend({
  /** Checks the status, and shows the body when it is another one. */
  async toHaveStatus(response: APIResponse, status: number) {
    const pass = response.status() === status;
    const body = pass ? "" : await response.text();
    return { pass, name: "toHaveStatus", message: () => `${response.url()}: expected ${status}, got ${response.status()}\n${body}` };
  },
  /** Checks the whole error answer: its status, its media type and exactly these fields. */
  async toBeProblem(response: APIResponse, status: number, detail: string, errors?: Record<string, string>) {
    const got = { status: response.status(), type: response.headers()["content-type"], body: await response.text() };
    const want = { type: "about:blank", title: TITLES[status], status, detail, ...(errors && { errors }) };
    let body: unknown;
    try { body = JSON.parse(got.body); } catch { body = got.body; }
    const pass = got.status === status && got.type === "application/problem+json; charset=utf-8" && isDeepStrictEqual(body, want);
    return { pass, name: "toBeProblem", message: () => `${response.url()}: expected ${status} ${JSON.stringify(want)}\ngot ${got.status} ${got.type} ${JSON.stringify(body)}` };
  },
});

export const INVALID = "Some fields are missing or wrong.";

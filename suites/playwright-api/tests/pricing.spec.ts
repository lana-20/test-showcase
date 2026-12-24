// Morpho Market's own pricing cases (demo-app/shop/pricing-cases.json), priced by
// the API. The file's other cases say what each planted bug does to a price; the
// store's unit tests run those.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { expect, INVALID, test } from "./fixtures";
import { PURCHASE } from "./store-api";

type Case = {
  name: string; cart: { id: string; variant?: string; qty: number }[]; coupon?: string; method?: string; state?: string;
  bugs?: string[]; times?: number; expect: Record<string, number | string>;
};
const cases = (JSON.parse(readFileSync(join(__dirname, "../../../demo-app/shop/pricing-cases.json"), "utf8")) as Case[])
  .filter((c) => !c.bugs && !c.times);
const FIELDS: Record<string, string> = { merch: "merchandise", discount: "discount", shipping: "shipping", tax: "tax", gift: "giftCards", total: "total" };

for (const c of cases) {
  test(`price ${c.name}`, async ({ api }) => {
    for (const { id, variant, qty } of c.cart) {
      // The cases name a phone case by its label; the API takes its id.
      const { variants } = await (await api.product(id)).json();
      const chosen = variants.find((v: { id: string; label: string }) => v.id === variant || v.label === variant);
      const added = await api.add({ product: id, variant: chosen?.id, quantity: qty, recipientEmail: id === "giftcard" ? "grace@example.com" : undefined });
      await expect(added).toHaveStatus(201);
    }
    if (c.coupon) {
      const response = await api.applyCode(c.coupon);
      if (c.expect.coupon_error) {
        await expect(response).toBeProblem(422, INVALID, { code: String(c.expect.coupon_error) });
        return;
      }
      await expect(response).toHaveStatus(200);
    }
    const response = await api.deliver(c.method, { ...PURCHASE.input.address, state: c.state ?? "CA" });
    await expect(response).toHaveStatus(200);
    const cart = await response.json();
    for (const [field, value] of Object.entries(c.expect)) {
      expect.soft(field === "grams" ? cart.weightGrams : cart.amounts[FIELDS[field]], field).toBe(value);
    }
  });
}

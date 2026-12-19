// Morpho Market's rules: catalog, pricing, checks on an address and a card, and
// the store's state. No page code here, so `node --test` can run it.
// The rules are Morpho Market's own (github.com/mobiumdev/morpho-market, SPEC.md),
// and pricing-cases.json is copied from it: integer cents and grams, no floats.

const size = (...ids) => ids.map((id) => ({ id, label: id }));

export const CATEGORIES = { apparel: "Apparel", drinkware: "Drinkware", accessories: "Accessories", giftcards: "Gift Cards" };

export const CATALOG = [
  { id: "tee", name: "Logo Tee", cents: 2400, grams: 200, category: "apparel", option: "Size", variants: size("XS", "S", "M", "L", "XL", "XXL"), blurb: "The morpho on soft cotton. XXL is $2.00 more." },
  { id: "hoodie", name: "Map Before You Tap Hoodie", cents: 5800, grams: 700, category: "apparel", option: "Size", variants: size("S", "M", "L", "XL"), soldOutVariants: ["XL"], blurb: "Heavyweight fleece for long test runs." },
  { id: "hat", name: "Morpho Dad Hat", cents: 2600, grams: 150, category: "apparel", blurb: "An embroidered butterfly, an adjustable strap." },
  { id: "beanie", name: "Headless Beanie", cents: 2200, grams: 120, category: "apparel", soldOut: true, blurb: "Runs without a window." },
  { id: "socks", name: "Zero Runtime Dependencies Socks", cents: 1399, grams: 80, category: "apparel", blurb: "Nothing to install on your feet." },
  { id: "mug", name: "Wait For It Mug", cents: 1600, grams: 400, category: "drinkware", blurb: "Auto-wait, in ceramic." },
  { id: "tumbler", name: "No sleep() Tumbler", cents: 3200, grams: 450, category: "drinkware", blurb: "Keeps coffee hot through a full sweep." },
  { id: "case", name: "Real Device Verified Phone Case", cents: 2900, grams: 60, category: "accessories", option: "Model", variants: [{ id: "iphone15", label: "iPhone 15" }, { id: "iphone17pro", label: "iPhone 17 Pro" }, { id: "pixel7", label: "Pixel 7" }, { id: "pixel8pro", label: "Pixel 8 Pro" }], blurb: "Measured on hardware, never merely compiled." },
  { id: "tote", name: "Leave Nothing On The Device Tote", cents: 1900, grams: 250, category: "accessories", blurb: "Carry everything off; leave nothing behind." },
  { id: "pins", name: "@e1 Enamel Pin Set", cents: 1200, grams: 50, category: "accessories", blurb: "Three refs, each resolving to exactly one pin." },
  { id: "magnet", name: "Works On My Emulator Magnet", cents: 599, grams: 20, category: "accessories", blurb: "For the fridge, not the phone." },
  { id: "stickers", name: "CHALLENGES Sticker Pack", cents: 749, grams: 10, category: "accessories", blurb: "Eight defects, die-cut." },
  { id: "giftcard", name: "Gift Card", cents: 0, grams: 0, category: "giftcards", digital: true, option: "Amount", variants: [{ id: "25", label: "$25" }, { id: "50", label: "$50" }], blurb: "Sent by email. No shipping, no tax, and codes don't apply." },
];
export const product = (id) => CATALOG.find((p) => p.id === id);

// ?bugs=a,b turns these on, for tests that must fail. All are off by default.
export const BUGS = {
  "tax-before-discount": "Tax is charged on merchandise before the code.",
  "free-shipping-before-discount": "The $75 free-shipping line is judged before the code.",
  "free-shipping-over": "$75.00 exactly does not ship free.",
  "round-down": "Percentages and tax are truncated, not rounded.",
  "coupon-twice": "The same code can be applied twice.",
  "expired-accepted": "EXPIRED20 gives 20% off.",
  "express-free": "SHIPFREE frees express too.",
  "xxl-no-surcharge": "The XXL tee costs the same as the others.",
  "out-of-stock-addable": "Out-of-stock items can be added to the cart.",
  "stale-badge": "The cart badge does not drop when items are removed.",
  "qty-eleven": "The quantity stepper goes to 11.",
  "declined-succeeds": "The declined card places an order.",
  "double-order": "Place order can be pressed twice while placing.",
  "sort-as-text": "Sorting by price compares prices as text.",
  "slow-catalog": "The catalog appears after 8 seconds.",
  "lost-delivery": "Going back from payment resets delivery to standard.",
  "stale-code-message": "A code refused after another refused code keeps the first one's message.",
};

// ---- pricing

// Demo rates in thousandths of a percent, and whether shipping is taxed.
export const TAX = {
  CA: { rate: 7250, shippingTaxed: false },
  NY: { rate: 8875, shippingTaxed: true },
  OR: { rate: 0, shippingTaxed: false },
  TX: { rate: 6250, shippingTaxed: true },
  WA: { rate: 6500, shippingTaxed: true },
};
const PICKUP_STATE = "CA";
const FREE_SHIPPING_AT = 7500;
const RATES = { standard: [599, 150], express: [1499, 250] };
const GIFT_AMOUNTS = { 25: 2500, 50: 5000 };
const CODES = {
  WELCOME10: { percent: 10, applied: "WELCOME10 applied: 10% off merchandise." },
  MOBIUM5: { off: 500, min: 3000, applied: "MOBIUM5 applied: $5.00 off." },
  SHIPFREE: { freeStandard: true, applied: "SHIPFREE applied: free standard shipping." },
  EXPIRED20: { expired: true, applied: "EXPIRED20 applied: 20% off merchandise." },
};

const halfUp = (n, d) => Math.floor((n * 2 + d) / (d * 2));
const truncate = (n, d) => Math.floor(n / d);
const sum = (items, of) => items.reduce((total, item) => total + of(item), 0);

/** "$1,234.56"; a negative amount is "-$6.40". */
export function money(cents) {
  const c = Math.abs(cents);
  return `${cents < 0 ? "-" : ""}$${Math.floor(c / 100).toLocaleString("en-US")}.${String(c % 100).padStart(2, "0")}`;
}

export function unitPrice({ id, variant }, bugs = new Set()) {
  if (id === "giftcard") return GIFT_AMOUNTS[variant];
  return product(id).cents + (id === "tee" && variant === "XXL" && !bugs.has("xxl-no-surcharge") ? 200 : 0);
}

export function shippingCost(method, grams) {
  if (method === "pickup") return 0;
  const [base, per] = RATES[method];
  return base + per * Math.ceil(Math.max(0, grams - 1000) / 500);
}

/** Prices an order, or returns { refused } with why its code was refused.
 *  `times` is 2 only under the coupon-twice bug. */
export function price(lines, { code = null, method = "standard", state = "CA", bugs = new Set(), times = 1 } = {}) {
  const round = bugs.has("round-down") ? truncate : halfUp;
  const cost = (l) => unitPrice(l, bugs) * l.qty;
  const merch = sum(lines.filter((l) => !product(l.id).digital), cost);
  const gift = sum(lines.filter((l) => product(l.id).digital), cost);
  const grams = sum(lines, (l) => product(l.id).grams * l.qty);

  let discount = 0;
  let freeStandard = false;
  if (code !== null) {
    let c = CODES[normalizeCode(code)];
    if (!c) return { refused: "That code isn't valid." };
    if (c.expired && bugs.has("expired-accepted")) c = { percent: 20 };
    if (c.expired) return { refused: "That code has expired." };
    if (merch === 0) return { refused: "Codes don't apply to gift cards." };
    if (merch < (c.min ?? 0)) return { refused: `Add ${money(c.min - merch)} more to use this code.` };
    if (c.percent) discount = round(merch * c.percent, 100);
    if (c.off) discount = c.off;
    freeStandard = Boolean(c.freeStandard);
    discount = Math.min(discount * times, merch);
  }

  const goods = merch - discount;
  let shipping = 0;
  if (merch > 0) {
    shipping = shippingCost(method, grams);
    const judged = bugs.has("free-shipping-before-discount") ? merch : goods;
    const free = bugs.has("free-shipping-over") ? judged > FREE_SHIPPING_AT : judged >= FREE_SHIPPING_AT;
    if (method === "standard" && (free || freeStandard)) shipping = 0;
    if (method === "express" && freeStandard && bugs.has("express-free")) shipping = 0;
  }
  const { rate, shippingTaxed } = TAX[merch > 0 && method === "pickup" ? PICKUP_STATE : state];
  const taxed = (bugs.has("tax-before-discount") ? merch : goods) + (shippingTaxed ? shipping : 0);
  const tax = round(taxed * rate, 100000);
  return { merch, discount, shipping, tax, gift, total: goods + shipping + tax + gift, grams };
}

export const normalizeCode = (raw) => raw.trim().toUpperCase();

// ---- what an address and a card must be

export const validEmail = (email) => /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email.trim());

/** Each field that fails, with what to do about it. `method` is null when nothing is shipped. */
export function addressErrors(a, method) {
  const errors = {};
  if (!a.name.trim()) errors.name = "Enter your name.";
  if (method === "standard" || method === "express") {
    if (!a.street.trim()) errors.street = "Enter a street address.";
    if (!a.city.trim()) errors.city = "Enter a city.";
    if (!(a.state in TAX)) errors.state = "Choose a state.";
    if (!/^\d{5}$/.test(a.zip.trim())) errors.zip = "Enter a 5-digit ZIP code.";
  }
  if (!validEmail(a.email)) errors.email = "Enter a valid email address.";
  return errors;
}

export const digitsOf = (text) => text.replace(/\D/g, "");

function luhn(digits) {
  const total = [...digits].reverse().reduce((soFar, ch, i) => {
    const d = Number(ch) * (i % 2 ? 2 : 1);
    return soFar + (d > 9 ? d - 9 : d);
  }, 0);
  return total % 10 === 0;
}

export function cardErrors(c, now = new Date()) {
  const errors = {};
  const digits = digitsOf(c.cardNumber);
  if (digits.length !== 16 || !luhn(digits)) errors.cardNumber = "Enter a valid card number.";
  const [, month, year] = c.cardExpiry.trim().match(/^(\d{2})\/(\d{2})$/)?.map(Number) ?? [];
  const thisMonth = now.getFullYear() * 12 + now.getMonth();
  if (!(month >= 1 && month <= 12) || (2000 + year) * 12 + month - 1 < thisMonth) {
    errors.cardExpiry = "Enter an expiry date that hasn't passed.";
  }
  if (!/^\d{3}$/.test(c.cardCvc)) errors.cardCvc = "Enter the 3-digit security code.";
  if (!c.cardName.trim()) errors.cardName = "Enter the name on the card.";
  return errors;
}

/** What a test card does: null approves, else the message it declines with. */
export function cardOutcome(number, bugs = new Set()) {
  if (digitsOf(number) === "4000000000000002" && !bugs.has("declined-succeeds")) return "Your card was declined.";
  if (digitsOf(number) === "4000000000009995") return "Insufficient funds.";
  return null;
}

/** How long placing takes: the slow test card takes six seconds. */
export const placingMillis = (number) => (digitsOf(number) === "4000000000000119" ? 6000 : 1500);

// ---- the store's state, kept across visits in `storage`

const EMPTY = () => ({ cart: [], code: null, codeTimes: 1, badge: 0, spent: [], orders: [], placed: 0 });
export const lineKey = (l) => (l.variant ? `${l.id}_${l.variant}` : l.id);
export function lineLabel(l) {
  const p = product(l.id);
  const variant = p.variants?.find((v) => v.id === l.variant);
  return variant ? `${p.name} (${variant.label})` : p.name;
}

export class Shop {
  static KEY = "morpho-market";

  constructor(storage, bugs = new Set()) {
    this.storage = storage;
    this.bugs = bugs;
    this.codeMessage = null; // { text, error }
    Object.assign(this, EMPTY(), JSON.parse(storage.getItem(Shop.KEY) ?? "{}"));
  }

  get maxQty() { return this.bugs.has("qty-eleven") ? 11 : 10; }
  get itemCount() { return sum(this.cart, (l) => l.qty); }
  get physical() { return this.cart.some((l) => !product(l.id).digital); }
  price(options = {}) {
    return price(this.cart, { code: this.code, times: this.codeTimes, bugs: this.bugs, ...options });
  }

  add(id, variant, qty, email = null) {
    const line = this.cart.find((l) => l.id === id && l.variant === variant);
    if (line) {
      line.qty = Math.min(line.qty + qty, this.maxQty);
      line.email = email ?? line.email;
    } else {
      this.cart.push({ id, variant, qty: Math.min(qty, this.maxQty), email });
    }
    this.changed();
  }

  setQty(key, qty) {
    if (qty <= 0) this.cart = this.cart.filter((l) => lineKey(l) !== key);
    else this.cart.find((l) => lineKey(l) === key).qty = Math.min(qty, this.maxQty);
    this.changed();
  }

  applyCode(raw) {
    const code = normalizeCode(raw);
    const refuse = (text) => { this.codeMessage = { text, error: true }; };
    if (!code) refuse("Enter a code.");
    else if (this.code === code && this.bugs.has("coupon-twice") && this.codeTimes < 2) this.codeTimes = 2;
    else if (this.code === code) refuse(`${code} is already applied.`);
    else if (this.code) refuse(`Remove ${this.code} to use another code.`);
    else if (this.spent.includes(code)) refuse("That code has already been used.");
    else {
      const { refused } = this.price({ code });
      if (!refused) {
        Object.assign(this, { code, codeTimes: 1, codeMessage: { text: CODES[code].applied, error: false } });
      } else if (!(this.bugs.has("stale-code-message") && this.codeMessage?.error)) {
        refuse(refused);
      }
    }
    this.save();
  }

  removeCode() {
    Object.assign(this, { code: null, codeTimes: 1, codeMessage: null });
    this.save();
  }

  /** The cart moved: a code that no longer qualifies comes off, saying why; the badge follows. */
  changed() {
    const { refused } = this.price();
    if (this.code && refused) {
      Object.assign(this, { code: null, codeTimes: 1, codeMessage: { text: refused, error: true } });
    }
    if (!(this.bugs.has("stale-badge") && this.itemCount < this.badge)) this.badge = this.itemCount;
    this.save();
  }

  /** The order as it stands when Place order is pressed. */
  order(method, address) {
    const shipped = this.physical;
    const { code, codeTimes: times } = this;
    const lines = this.cart.map((l) => ({ ...l }));
    const amounts = this.price({ method, state: address.state || "CA" });
    return { lines, code, times, method: shipped ? method : null, address: { ...address }, ...amounts };
  }

  place(order) {
    this.placed += 1;
    const placed = { number: `MS-${String(this.placed).padStart(6, "0")}`, ...order };
    this.orders.unshift(placed);
    if (order.code === "WELCOME10") this.spent.push("WELCOME10");
    Object.assign(this, { cart: [], code: null, codeTimes: 1, codeMessage: null });
    this.changed();
    return placed;
  }

  save() {
    const state = Object.fromEntries(Object.keys(EMPTY()).map((key) => [key, this[key]]));
    this.storage.setItem(Shop.KEY, JSON.stringify(state));
  }
}

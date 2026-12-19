// Morpho Market's pages. The rules live in store.js. Each route renders once;
// after that, what changes is written in place, so an element a test (or a
// person) holds stays the same element.
// data-testid values are the ids the Android and iOS apps use.
import {
  addressErrors, BUGS, cardErrors, cardOutcome, CATALOG, CATEGORIES, digitsOf, lineKey, lineLabel, money,
  placingMillis, product, Shop, TAX, unitPrice, validEmail,
} from "./store.js";

const asked = (new URLSearchParams(location.search).get("bugs") ?? "").split(",").filter(Boolean);
const bugs = new Set(asked.filter((id) => id in BUGS));
const shop = new Shop(localStorage, bugs);
const view = document.getElementById("view");
const blankCheckout = () => ({
  method: "standard",
  address: { name: "", street: "", city: "", state: "", zip: "", email: "" },
  card: { cardNumber: "", cardExpiry: "", cardCvc: "", cardName: "" },
});
let checkout = blankCheckout(); // in memory only: a card number is never stored

const METHODS = {
  standard: "Standard, 3–5 days", express: "Express, 1–2 days", pickup: "Pickup: San Francisco store",
};
const methodLabel = (m) => METHODS[m] ?? "Delivered by email";
const plural = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;

const ESCAPES = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
const esc = (text) => String(text).replace(/[&<>"']/g, (c) => ESCAPES[c]);
const $ = (testId, root = document) => root.querySelector(`[data-testid="${CSS.escape(testId)}"]`);
const on = (testId, event, handler) => $(testId).addEventListener(event, handler);

/** Writes text into a message element, or hides it. */
function say(testId, text, error = true) {
  const el = $(testId);
  el.textContent = text ?? "";
  el.hidden = !text;
  el.classList.toggle("error", error);
}

const photo = (id) => `<img src="img/${id}.jpg" alt="" width="640" height="427">`;

function showBadge() {
  const badge = document.getElementById("badge");
  badge.textContent = shop.badge;
  badge.hidden = shop.badge === 0;
  $("tab_cart").setAttribute("aria-label", `Cart, ${plural(shop.badge, "item")}`);
}

/** The summary rows, each amount with its id, on every page that shows the money. */
function summary(o, { code, shipping, tax, totalLabel, total }) {
  const row = (label, value, id, cls = "") =>
    `<div class="${cls}"><dt>${esc(label)}</dt><dd data-testid="${id}">${esc(value)}</dd></div>`;
  return `<dl class="summary">
    ${row("Merchandise", money(o.merch), "sumMerch")}
    ${o.discount ? row(`Discount (${code})`, money(-o.discount), "sumDiscount") : ""}
    ${o.gift ? row("Gift cards", money(o.gift), "sumGift") : ""}
    ${o.merch ? row("Shipping", shipping ?? (o.shipping ? money(o.shipping) : "Free"), "sumShipping") : ""}
    ${o.merch || !tax ? row("Tax", tax ?? money(o.tax), "sumTax") : ""}
    ${row(totalLabel, money(total), "sumTotal", "total")}
  </dl>`;
}

// ---- Shop

const listPrice = (p) => (p.digital ? 2500 : p.cents);
const priceText = (p) => (p.digital ? `${money(2500)} or ${money(5000)}` : money(p.cents));
const SORTS = {
  featured: ["Featured", null],
  price_asc: ["Price: low to high", (a, b) => listPrice(a) - listPrice(b)],
  price_desc: ["Price: high to low", (a, b) => listPrice(b) - listPrice(a)],
  name: ["Name", (a, b) => a.name.localeCompare(b.name)],
};

function catalogPage() {
  const chip = (id, label) => `<button type="button" class="chip" data-testid="category_${id}" data-category="${id}"
    aria-pressed="${id === "all"}">${esc(label)}</button>`;
  view.innerHTML = `
    <div class="tools">
      <input type="search" data-testid="searchField" placeholder="Search" aria-label="Search" autocomplete="off">
      <div class="chips" role="group" aria-label="Category">
        ${chip("all", "All")}${Object.entries(CATEGORIES).map(([id, label]) => chip(id, label)).join("")}
      </div>
      <p data-testid="resultCount" role="status"></p>
      <label class="sort">Sort <select data-testid="sortMenu">
        ${Object.entries(SORTS).map(([id, [label]]) => `<option value="${id}">${label}</option>`).join("")}
      </select></label>
    </div>
    <p data-testid="catalogLoading" role="status" hidden>Loading the catalog…</p>
    <p data-testid="noResults" hidden></p>
    <ul class="catalog" data-testid="catalogList"></ul>`;
  let category = "all";

  function show() {
    const query = $("searchField").value.trim();
    let [, compare] = SORTS[$("sortMenu").value];
    if (bugs.has("sort-as-text") && $("sortMenu").value.startsWith("price")) {
      const sign = $("sortMenu").value === "price_asc" ? 1 : -1;
      compare = (a, b) => sign * (money(listPrice(a)) < money(listPrice(b)) ? -1 : 1);
    }
    const shown = CATALOG
      .filter((p) => category === "all" || p.category === category)
      .filter((p) => p.name.toLowerCase().includes(query.toLowerCase()));
    if (compare) shown.sort(compare);
    $("catalogList").innerHTML = shown.map((p) => `<li><a class="card" href="#/product/${p.id}" data-testid="product_${p.id}">
      ${photo(p.id)}<strong>${esc(p.name)}</strong>
      <span data-testid="price_${p.id}">${priceText(p)}</span>
      ${p.soldOut ? `<span class="error" data-testid="stock_${p.id}">Out of stock</span>` : ""}</a></li>`).join("");
    $("resultCount").textContent = plural(shown.length, "item");
    say("noResults", shown.length ? null : `No products match "${query}".`, false);
  }

  on("searchField", "input", show);
  on("sortMenu", "change", show);
  for (const button of view.querySelectorAll("[data-category]")) {
    button.addEventListener("click", () => {
      category = button.dataset.category;
      for (const b of view.querySelectorAll("[data-category]")) b.setAttribute("aria-pressed", b === button);
      show();
    });
  }
  if (bugs.has("slow-catalog")) {
    const loading = $("catalogLoading");
    loading.hidden = false;
    setTimeout(() => { if (loading.isConnected) { loading.hidden = true; show(); } }, 8000);
  } else {
    show();
  }
}

// ---- Product

function productPage(id) {
  const p = product(id);
  const prefix = p.option?.toLowerCase();
  let variant = null;
  let qty = 1;
  let noticeTimer;
  view.innerHTML = `<article class="product">
    ${photo(id)}
    <div>
      <h2 data-testid="productTitle">${esc(p.name)}</h2>
      <p class="price" data-testid="productPrice">${priceText(p)}</p>
      <p>${esc(p.blurb)}</p>
      ${p.soldOut ? '<p class="error" data-testid="productStock">Out of stock</p>' : ""}
      ${p.variants ? `<fieldset><legend>${p.option}</legend><div class="chips">${p.variants.map((v) =>
        `<button type="button" class="chip" data-testid="${prefix}_${v.id}" data-variant="${v.id}" aria-pressed="false">${v.label}</button>`,
      ).join("")}</div></fieldset>` : ""}
      <p data-testid="variantStock" hidden></p>
      ${p.digital ? `<label class="field">Recipient email
        <input type="email" data-testid="giftEmail" autocomplete="off"></label>
        <p data-testid="giftEmailError" hidden></p>` : ""}
      <div class="quantity" role="group" aria-label="Quantity"><span>Quantity</span>
        <button type="button" data-testid="qtyMinus" aria-label="One fewer">−</button>
        <output data-testid="qtyValue">1</output>
        <button type="button" data-testid="qtyPlus" aria-label="One more">+</button></div>
      <button type="button" class="primary" data-testid="addToCart">Add to cart</button>
    </div>
    <div class="notice" role="status"><span data-testid="addedNotice" hidden>Added to cart</span>
      <a href="#/cart" data-testid="viewCart" hidden>View cart</a></div>
  </article>`;

  function show() {
    const soldOut = p.soldOut || p.soldOutVariants?.includes(variant);
    if (variant) $("productPrice").textContent = money(unitPrice({ id, variant }, bugs));
    if (!p.soldOut) say("variantStock", soldOut ? `Out of stock in ${p.variants.find((v) => v.id === variant).label}` : null);
    $("qtyValue").textContent = qty;
    $("qtyMinus").disabled = qty <= 1;
    $("qtyPlus").disabled = qty >= shop.maxQty;
    $("addToCart").disabled = (p.variants && !variant) || (soldOut && !bugs.has("out-of-stock-addable"));
  }

  for (const button of view.querySelectorAll("[data-variant]")) {
    button.addEventListener("click", () => {
      variant = button.dataset.variant;
      for (const b of view.querySelectorAll("[data-variant]")) b.setAttribute("aria-pressed", b === button);
      show();
    });
  }
  on("qtyMinus", "click", () => { qty -= 1; show(); });
  on("qtyPlus", "click", () => { qty += 1; show(); });
  on("addToCart", "click", () => {
    const email = p.digital ? $("giftEmail").value.trim() : null;
    if (p.digital) {
      say("giftEmailError", validEmail(email) ? null : "Enter a valid email address.");
      if (!validEmail(email)) return;
    }
    shop.add(id, variant, qty, email);
    showBadge();
    const notice = [$("addedNotice"), $("viewCart")];
    notice.forEach((el) => { el.hidden = false; });
    clearTimeout(noticeTimer);
    noticeTimer = setTimeout(() => notice.forEach((el) => { el.hidden = true; }), 4000);
  });
  show();
}

// ---- Cart

function cartPage() {
  view.innerHTML = `<div class="narrow">
    <div class="empty" hidden><p data-testid="emptyCart">Your cart is empty</p>
      <a href="#/" data-testid="keepShopping">Keep shopping</a></div>
    <ul class="lines" data-testid="cartList" aria-label="Cart">${shop.cart.map(lineItem).join("")}</ul>
    <form class="code" novalidate>
      <label class="field">Discount code <input data-testid="codeField" autocomplete="off" autocapitalize="characters"></label>
      <button data-testid="applyCode">Apply</button>
      <p data-testid="codeMessage" role="status" hidden></p>
      <button type="button" class="link" data-testid="removeCode" hidden></button>
    </form>
    <div id="summary"></div>
    <button type="button" class="primary" data-testid="checkoutBtn">Checkout</button>
    <dialog aria-labelledby="question"><h2 id="question"></h2>
      <button type="button" data-testid="removeCancel">Cancel</button>
      <button type="button" data-testid="removeConfirm">Remove</button></dialog></div>`;
  const dialog = view.querySelector("dialog");
  let asking;

  function lineItem(line) {
    const key = lineKey(line);
    const label = esc(lineLabel(line));
    return `<li data-testid="line_${key}" data-key="${key}">${photo(line.id)}
      <div><strong>${label}</strong><small>${money(unitPrice(line, bugs))} each</small>
        <span data-testid="lineTotal_${key}"></span></div>
      <div class="quantity" role="group" aria-label="Quantity of ${label}">
        <button type="button" data-testid="lineMinus_${key}" data-by="-1" aria-label="One fewer ${label}">−</button>
        <output data-testid="lineQty_${key}"></output>
        <button type="button" data-testid="linePlus_${key}" data-by="1" aria-label="One more ${label}">+</button></div></li>`;
  }

  function show() {
    for (const item of view.querySelectorAll("[data-key]")) {
      const line = shop.cart.find((l) => lineKey(l) === item.dataset.key);
      if (!line) { item.remove(); continue; }
      $(`lineTotal_${item.dataset.key}`).textContent = money(unitPrice(line, bugs) * line.qty);
      $(`lineQty_${item.dataset.key}`).textContent = line.qty;
      $(`linePlus_${item.dataset.key}`).disabled = line.qty >= shop.maxQty;
    }
    const empty = shop.cart.length === 0;
    view.querySelector(".empty").hidden = !empty;
    view.querySelector(".code").hidden = empty;
    $("checkoutBtn").disabled = empty;
    say("codeMessage", shop.codeMessage?.text, shop.codeMessage?.error);
    $("removeCode").hidden = !shop.code;
    $("removeCode").textContent = `Remove code ${shop.code}`;
    const o = shop.price();
    document.getElementById("summary").innerHTML = summary(o, {
      code: shop.code, shipping: "Calculated at checkout", tax: "Calculated at checkout",
      totalLabel: "Estimated total", total: o.merch - o.discount + o.gift,
    });
    showBadge();
  }

  $("cartList").addEventListener("click", (event) => {
    const button = event.target.closest("[data-by]");
    if (!button) return;
    const line = shop.cart.find((l) => lineKey(l) === button.closest("[data-key]").dataset.key);
    const qty = line.qty + Number(button.dataset.by);
    if (qty > 0) { shop.setQty(lineKey(line), qty); show(); return; }
    asking = lineKey(line); // the last one: ask first
    document.getElementById("question").textContent = `Remove ${lineLabel(line)}?`;
    dialog.showModal();
  });
  on("removeCancel", "click", () => dialog.close());
  on("removeConfirm", "click", () => { dialog.close(); shop.setQty(asking, 0); show(); });
  view.querySelector(".code").addEventListener("submit", (event) => {
    event.preventDefault();
    shop.applyCode($("codeField").value);
    show();
  });
  on("removeCode", "click", () => { shop.removeCode(); $("codeField").value = ""; show(); });
  on("checkoutBtn", "click", () => { location.hash = shop.physical ? "#/delivery" : "#/address"; });
  show();
}

// ---- Checkout: delivery, address, payment, review

function deliveryPage() {
  view.innerHTML = `<form class="narrow" novalidate>
    <fieldset class="methods"><legend>How should it reach you?</legend>${Object.keys(METHODS).map((m) => {
      const cost = shop.price({ method: m }).shipping;
      return `<label><input type="radio" name="method" value="${m}" data-testid="ship_${m}"> ${METHODS[m]}
        <span data-testid="shipPrice_${m}">${cost ? money(cost) : "Free"}</span></label>`;
    }).join("")}</fieldset>
    <div id="summary"></div>
    <button class="primary" data-testid="continueDelivery">Continue</button></form>`;
  const form = view.querySelector("form");
  const show = () => {
    const o = shop.price({ method: checkout.method });
    document.getElementById("summary").innerHTML = summary(o, {
      code: shop.code, tax: "Calculated with your address", totalLabel: "Before tax", total: o.total - o.tax,
    });
  };
  form.method.value = checkout.method;
  form.addEventListener("change", () => { checkout.method = form.method.value; show(); });
  form.addEventListener("submit", (event) => { event.preventDefault(); location.hash = "#/address"; });
  show();
}

/** A labeled input and, under it, its error, which the input is described by. */
const field = (name, label, attributes = "") => `<label class="field">${label}
  <input name="${name}" data-testid="field_${name}" aria-describedby="error_${name}" ${attributes}></label>${errorFor(name)}`;
const errorFor = (name) => `<p id="error_${name}" data-testid="error_${name}" hidden></p>`;

/** Keeps `values` as the form is typed in; on submit, shows the errors or moves on. */
function formPage({ heading, fields, button, values, tidy = {}, check, next }) {
  view.innerHTML = `<form class="narrow" novalidate><h2>${heading}</h2>${fields}${button}</form>`;
  const form = view.querySelector("form");
  const inputs = [...form.querySelectorAll("input, select")];
  for (const input of inputs) {
    input.value = values[input.name];
    const keep = () => {
      if (tidy[input.name]) input.value = tidy[input.name](input.value);
      values[input.name] = input.value;
    };
    input.addEventListener("input", keep);
    input.addEventListener("change", keep); // a select may send only this one
  }
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const errors = check();
    for (const input of inputs) {
      say(`error_${input.name}`, errors[input.name]);
      input.setAttribute("aria-invalid", input.name in errors);
    }
    const first = inputs.find((input) => input.name in errors);
    if (first) first.focus();
    else location.hash = next;
  });
}

function addressPage() {
  const method = shop.physical ? checkout.method : null;
  const shipped = method === "standard" || method === "express";
  formPage({
    heading: shipped ? "Where should we send it?" : "Who is it for?",
    fields: `${field("name", "Full name", 'autocomplete="name"')}
      ${shipped ? `${field("street", "Street address", 'autocomplete="address-line1"')}
        ${field("city", "City", 'autocomplete="address-level2"')}
        <label class="field">State <select name="state" data-testid="statePicker" aria-describedby="error_state">
          <option value="">Choose a state</option>${Object.keys(TAX).map((st) => `<option value="${st}">${st}</option>`).join("")}
        </select></label>${errorFor("state")}
        <p class="hint">We ship to CA, NY, OR, TX and WA.</p>
        ${field("zip", "ZIP code", 'inputmode="numeric" autocomplete="postal-code"')}` : ""}
      ${field("email", "Email for the receipt", 'type="email" autocomplete="email"')}`,
    button: '<button class="primary" data-testid="continueBtn">Continue</button>',
    values: checkout.address,
    tidy: { zip: (v) => digitsOf(v).slice(0, 5) },
    check: () => addressErrors(checkout.address, method),
    next: "#/payment",
  });
}

function paymentPage() {
  formPage({
    heading: "Pay by card",
    fields: `<p class="hint">Test cards only: nothing is charged. 4242 4242 4242 4242 is approved.</p>
      ${field("cardNumber", "Card number", 'inputmode="numeric" autocomplete="off"')}
      ${field("cardExpiry", "Expiry (MM/YY)", 'inputmode="numeric" autocomplete="off"')}
      ${field("cardCvc", "Security code", 'type="password" inputmode="numeric" autocomplete="off"')}
      ${field("cardName", "Name on card", 'autocomplete="off"')}`,
    button: '<button class="primary" data-testid="continuePayment">Review order</button>',
    values: checkout.card,
    tidy: {
      cardNumber: (v) => digitsOf(v).slice(0, 16).replace(/(\d{4})(?=\d)/g, "$1 "),
      cardExpiry: (v) => digitsOf(v).slice(0, 4).replace(/^(\d{2})(?=\d)/, "$1/"),
      cardCvc: (v) => digitsOf(v).slice(0, 3),
    },
    check: () => cardErrors(checkout.card),
    next: "#/review",
  });
}

function reviewPage() {
  const { method, address: a, card } = checkout;
  const o = shop.order(method, a);
  const to = o.method && o.method !== "pickup" ? `${a.name}, ${a.street}, ${a.city}, ${a.state} ${a.zip}` : a.name;
  view.innerHTML = `<div class="narrow">
    <ul class="review">${shop.cart.map((l) => `<li data-testid="reviewLine_${lineKey(l)}">
      <span>${esc(lineLabel(l))} × ${l.qty}</span><span>${money(unitPrice(l, bugs) * l.qty)}</span></li>`).join("")}</ul>
    <p><strong data-testid="reviewDelivery">${methodLabel(o.method)}</strong><br>
      <span data-testid="reviewAddress">${esc(to)}</span><br>
      <small>Receipt to ${esc(a.email)}</small><br>
      <span data-testid="reviewCard">Card ending ${digitsOf(card.cardNumber).slice(-4)}</span></p>
    ${summary(o, { code: o.code, totalLabel: "Total", total: o.total })}
    <p class="hint" data-testid="taxNote">Tax rates here are demo rates.</p>
    <p data-testid="paymentError" role="alert" hidden></p>
    <button type="button" class="primary" data-testid="placeOrder">Place order</button>
    <p data-testid="placingOrder" role="status" hidden>Placing your order…</p></div>`;
  let placing = 0;
  const show = () => {
    $("placeOrder").disabled = placing > 0 && !bugs.has("double-order");
    $("placingOrder").hidden = placing === 0;
  };
  on("placeOrder", "click", () => {
    const order = shop.order(method, a); // the cart as it is at the press
    say("paymentError", null);
    placing += 1;
    show();
    setTimeout(() => {
      placing -= 1;
      const declined = cardOutcome(card.cardNumber, bugs);
      if (!declined) {
        const { number } = shop.place(order);
        checkout = blankCheckout();
        location.replace(`#/confirmation/${number}`);
      } else if ($("placeOrder")) {
        say("paymentError", declined);
        show();
      }
    }, placingMillis(card.cardNumber));
  });
}

// ---- After the order

const orderFrom = (number) => shop.orders.find((o) => o.number === number);

function confirmationPage(number) {
  const o = orderFrom(number);
  view.innerHTML = `<div class="narrow thanks"><img src="img/mark.svg" alt="" width="120" height="120">
    <h2 data-testid="orderNumber">Order ${o.number} placed</h2>
    <p class="price" data-testid="confirmTotal">${money(o.total)}</p>
    <p>No receipt is sent: this is a demo store.</p>
    <a class="primary" href="#/" data-testid="keepShopping">Keep shopping</a></div>`;
}

function ordersPage() {
  view.innerHTML = shop.orders.length === 0
    ? '<div class="narrow empty"><p data-testid="noOrders">No orders yet</p><a href="#/" data-testid="keepShopping">Keep shopping</a></div>'
    : `<div class="narrow"><p data-testid="orderCount">${plural(shop.orders.length, "order")}</p>
      <ul class="orders" data-testid="orderList">${shop.orders.map((o) => `<li>
        <a href="#/orders/${o.number}" data-testid="order_${o.number}"><span><strong>${o.number}</strong>
          <small>${plural(o.lines.reduce((n, l) => n + l.qty, 0), "item")} · ${methodLabel(o.method)}</small></span>
          <span>${money(o.total)}</span></a></li>`).join("")}</ul></div>`;
}

function receiptPage(number) {
  const o = orderFrom(number);
  view.innerHTML = `<div class="narrow"><h2 data-testid="receiptNumber">${o.number}</h2>
    <ul class="review">${o.lines.map((l) => `<li>${esc(lineLabel(l))} × ${l.qty}</li>`).join("")}</ul>
    <p data-testid="receiptDelivery">${methodLabel(o.method)}</p>
    ${summary(o, { code: o.code, totalLabel: "Total", total: o.total })}</div>`;
}

// ---- Routes: [pattern, title, page, where Back goes, whether it may open]

const hasCart = () => shop.cart.length > 0;
const hasAddress = () => hasCart() && !Object.keys(addressErrors(checkout.address, shop.physical ? checkout.method : null)).length;
const hasCard = () => hasAddress() && !Object.keys(cardErrors(checkout.card)).length;
const ROUTES = [
  [/^\/?$/, () => "Morpho Market", catalogPage],
  [/^\/product\/(\w+)$/, (id) => product(id).name, productPage, "#/", product],
  [/^\/cart$/, () => "Cart", cartPage],
  [/^\/delivery$/, () => "Delivery", deliveryPage, "#/cart", hasCart],
  [/^\/address$/, () => "Address", addressPage, () => (shop.physical ? "#/delivery" : "#/cart"), hasCart],
  [/^\/payment$/, () => "Payment", paymentPage, "#/address", hasAddress],
  [/^\/review$/, () => "Review", reviewPage, "#/payment", hasCard],
  [/^\/confirmation\/([\w-]+)$/, () => "Thank you", confirmationPage, "#/", orderFrom],
  [/^\/orders$/, () => "Orders", ordersPage],
  [/^\/orders\/([\w-]+)$/, (number) => number, receiptPage, "#/orders", orderFrom],
];

let shown; // the route on screen
function route({ first = false } = {}) {
  const path = decodeURI(location.hash.slice(1));
  // lost-delivery: going back from payment forgets the delivery chosen.
  if (bugs.has("lost-delivery") && shown === "/payment" && path === "/address") checkout.method = "standard";
  const [found, args] = ROUTES.map((r) => [r, path.match(r[0])?.slice(1)]).find(([, match]) => match) ?? [];
  if (!found || (found[4] && !found[4](...args))) { location.replace("#/"); return; }
  shown = path;
  const [, title, page, parent] = found;
  const name = title(...args);
  document.getElementById("title").textContent = name;
  document.title = name === "Morpho Market" ? name : `${name} · Morpho Market`;
  const back = document.getElementById("back");
  back.hidden = !parent;
  back.href = (typeof parent === "function" ? parent() : parent) ?? "#/";
  const tab = /^\/orders/.test(path) ? "orders" : /^\/(cart|delivery|address|payment|review)/.test(path) ? "cart" : "shop";
  for (const t of ["shop", "cart", "orders"]) {
    if (t === tab) $(`tab_${t}`).setAttribute("aria-current", "page");
    else $(`tab_${t}`).removeAttribute("aria-current");
  }
  page(...args);
  showBadge();
  if (!first) { // a new page starts at its top, and a screen reader says its title
    scrollTo(0, 0);
    document.getElementById("title").focus({ preventScroll: true });
  }
}

if (asked.length) {
  const unknown = asked.filter((id) => !(id in BUGS));
  say("bugBanner", unknown.length ? `Not a bug: ${unknown.join(", ")}` : `Planted bugs on: ${[...bugs].join(", ")}`);
}
addEventListener("hashchange", () => route());
route({ first: true });

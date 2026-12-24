"""Page objects for the Morpho Market web store, shared by the browser MCP
suites, so every server makes the same purchase on the same pages.

Each suite brings a Browser: the five things the pages need, done with its own
server's tools. An Element names one thing on a page both ways a server can ask
for it: by test ID, and by role and accessible name."""

from __future__ import annotations

import abc
import asyncio
import json
import os
import time
from dataclasses import dataclass
from typing import Any

import allure

WAIT_S = 10
POLL_S = 0.1


@dataclass(frozen=True)
class Element:
    testid: str
    role: str
    name: str
    # The name only begins this way: a product's link goes on with its price.
    prefix: bool = False

    @property
    def css(self) -> str:
        return f'[data-testid="{self.testid}"]'

    def named(self, name: str) -> bool:
        return name.startswith(self.name) if self.prefix else name == self.name


class Browser(abc.ABC):
    """A browser behind an MCP server. Actions wait for their element."""

    @abc.abstractmethod
    async def open(self, url: str) -> None: ...

    @abc.abstractmethod
    async def click(self, element: Element) -> None: ...

    @abc.abstractmethod
    async def fill(self, element: Element, text: str) -> None: ...

    @abc.abstractmethod
    async def choose(self, element: Element, value: str) -> None:
        """Choose an option of a select."""

    @abc.abstractmethod
    async def read(self, expression: str) -> str:
        """The string a JavaScript expression gives in the page."""


class Page:
    def __init__(self, browser: Browser):
        self.browser = browser

    async def _expect(self, what: str, testid: str, expression: str, expected: Any) -> None:
        """Reads a value of the element until it is the expected one."""
        find = f"document.querySelector('[data-testid=\"{testid}\"]')"
        script = f"JSON.stringify((e => {expression})({find}) ?? null)"
        with allure.step(f"{what} is {json.dumps(expected, ensure_ascii=False)}"):
            deadline = time.monotonic() + WAIT_S
            while (actual := json.loads(await self.browser.read(script))) != expected:
                assert time.monotonic() < deadline, f"{what} is {actual!r} after {WAIT_S} s, expected {expected!r}"
                await asyncio.sleep(POLL_S)

    async def expect_text(self, testid: str, text: str) -> None:
        await self._expect(testid, testid, "e?.textContent.trim()", text)

    async def expect_visible(self, testid: str, visible: bool = True) -> None:
        await self._expect(f"{testid} visible", testid, "!!e && e.getClientRects().length > 0", visible)

    async def expect_disabled(self, testid: str) -> None:
        await self._expect(f"{testid} disabled", testid, "e?.disabled", True)

    async def expect_cart_count(self, count: int) -> None:
        """The Cart link says its count in its name, as a screen reader reads it."""
        await self._expect("Cart link", "tab_cart", "e?.getAttribute('aria-label')",
                           f"Cart, {count} item{'' if count == 1 else 's'}")

    async def view_cart(self) -> "CartPage":
        await self.browser.click(Element("tab_cart", "link", "Cart, ", prefix=True))
        await self.expect_visible("cartList")
        return CartPage(self.browser)

    async def open_orders(self) -> "OrdersPage":
        await self.browser.click(Element("tab_orders", "link", "Orders"))
        return OrdersPage(self.browser)


class CatalogPage(Page):
    async def open(self, base_url: str) -> "CatalogPage":
        """The store as a new browser sees it: empty cart, no orders, no code used.
        SHOP_BUGS plants bugs by name (demo-app/shop/store.js), to see the tests fail."""
        bugs = os.environ.get("SHOP_BUGS")
        with allure.step("Open Morpho Market"):
            await self.browser.open(f"{base_url}shop/index.html" + (f"?bugs={bugs}" if bugs else ""))
        await self.expect_visible("catalogList")
        return self

    async def open_product(self, product: str, title: str) -> "ProductPage":
        with allure.step(f"Open {title}"):
            await self.browser.click(Element(f"product_{product}", "link", title, prefix=True))
            await self.expect_text("productTitle", title)
        return ProductPage(self.browser)


class ProductPage(Page):
    async def add_to_cart(self, size: str | None = None, quantity: int = 1) -> None:
        with allure.step(f"Add {quantity} to the cart" + (f", size {size}" if size else "")):
            if size:
                await self.browser.click(Element(f"size_{size}", "button", size))
            await self.raise_quantity(quantity)
            await self.add()

    async def raise_quantity(self, to: int) -> None:
        """From 1, which a product opens with."""
        for _ in range(to - 1):
            await self.browser.click(Element("qtyPlus", "button", "One more"))
        await self.expect_text("qtyValue", str(to))

    async def expect_no_more(self) -> None:
        await self.expect_disabled("qtyPlus")

    async def add(self) -> None:
        await self.browser.click(Element("addToCart", "button", "Add to cart"))
        await self.expect_visible("addedNotice")

    async def back_to_catalog(self) -> CatalogPage:
        await self.browser.click(Element("backBtn", "link", "Back"))
        await self.expect_visible("catalogList")
        return CatalogPage(self.browser)


class CartPage(Page):
    async def apply_code(self, code: str) -> None:
        with allure.step(f"Apply the code {code}"):
            await self.browser.fill(Element("codeField", "textbox", "Discount code"), code)
            await self.browser.click(Element("applyCode", "button", "Apply"))

    async def expect_code_message(self, message: str) -> None:
        await self.expect_text("codeMessage", message)

    async def expect_total(self, amount: str) -> None:
        await self.expect_text("sumTotal", amount)

    async def expect_quantity(self, product: str, quantity: int) -> None:
        await self.expect_text(f"lineQty_{product}", str(quantity))

    async def expect_no_more(self, product: str) -> None:
        await self.expect_disabled(f"linePlus_{product}")

    async def remove_last(self, product: str, title: str) -> None:
        """Taking one from a line of one asks first."""
        with allure.step(f"Remove {title}"):
            await self.browser.click(Element(f"lineMinus_{product}", "button", f"One fewer {title}"))
            await self.browser.click(Element("removeConfirm", "button", "Remove"))

    async def expect_empty(self, message: str) -> None:
        await self.expect_text("emptyCart", message)
        await self.expect_visible("emptyCart")

    async def checkout(self) -> "CheckoutPages":
        await self.browser.click(Element("checkoutBtn", "button", "Checkout"))
        return CheckoutPages(self.browser)


class CheckoutPages(Page):
    """Delivery, then the address, then payment."""

    DELIVERY = {"standard": "Standard, ", "express": "Express, ", "pickup": "Pickup: "}
    FIELDS = {"name": "Full name", "street": "Street address", "city": "City", "zip": "ZIP code",
              "email": "Email for the receipt", "cardNumber": "Card number", "cardExpiry": "Expiry (MM/YY)",
              "cardCvc": "Security code", "cardName": "Name on card"}

    async def choose_delivery(self, method: str) -> None:
        with allure.step(f"Delivery: {method}"):
            await self.browser.click(Element(f"ship_{method}", "radio", self.DELIVERY[method], prefix=True))
            await self.browser.click(Element("continueDelivery", "button", "Continue"))

    async def enter_address(self, to: dict) -> None:
        with allure.step(f"Ship to {to['name']}, {to['city']}, {to['state']}"):
            await self._fill(name=to["name"], street=to["street"], city=to["city"])
            await self.browser.choose(Element("statePicker", "combobox", "State"), to["state"])
            await self._fill(zip=to["zip"], email=to["email"])
            await self._continue()

    async def pay_with(self, card: dict) -> "ReviewPage":
        with allure.step(f"Pay with the card ending {card['number'][-4:]}"):
            await self._fill(cardNumber=card["number"], cardExpiry=card["expiry"], cardCvc=card["cvc"],
                             cardName=card["name"])
            await self.browser.click(Element("continuePayment", "button", "Review order"))
            await self.expect_visible("placeOrder")
        return ReviewPage(self.browser)

    async def _fill(self, **fields: str) -> None:
        for name, text in fields.items():
            await self.browser.fill(Element(f"field_{name}", "textbox", self.FIELDS[name]), text)

    async def _continue(self) -> None:
        await self.browser.click(Element("continueBtn", "button", "Continue"))


class ReviewPage(Page):
    SUMMARY = {"merchandise": "sumMerch", "discount": "sumDiscount", "shipping": "sumShipping",
               "tax": "sumTax", "total": "sumTotal"}

    async def expect_summary(self, **amounts: str) -> None:
        for name, amount in amounts.items():
            await self.expect_text(self.SUMMARY[name], amount)

    async def expect_payment_error(self, message: str) -> None:
        await self.expect_text("paymentError", message)
        await self.expect_visible("paymentError")

    async def place_order(self) -> "ConfirmationPage":
        await self.browser.click(Element("placeOrder", "button", "Place order"))
        return ConfirmationPage(self.browser)


class ConfirmationPage(Page):
    async def expect_placed(self, number: str, total: str) -> None:
        await self.expect_number(number)
        await self.expect_text("confirmTotal", total)

    async def expect_number(self, number: str) -> None:
        await self.expect_text("orderNumber", f"Order {number} placed")

    async def keep_shopping(self) -> CatalogPage:
        await self.browser.click(Element("keepShopping", "link", "Keep shopping"))
        await self.expect_visible("catalogList")
        return CatalogPage(self.browser)


class OrdersPage(Page):
    async def expect_only(self, number: str) -> None:
        await self.expect_text("orderCount", "1 order")
        await self.expect_visible(f"order_{number}")

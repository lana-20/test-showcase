"""Page objects for Morpho Market, the web store under test. They own every
locator, so the tests read as a shopper's steps. Vibium waits for an element to
be ready before it clicks or fills; the expect_ methods wait in the page, with
wait_for_function, until it shows exactly that text."""

from __future__ import annotations

import json
import os

import allure

WAIT_MS = 10_000


class Page:
    def __init__(self, page):
        self.page = page

    def find(self, testid: str):
        return self.page.find(testid=testid)

    def click(self, testid: str) -> None:
        self.find(testid).click()

    def fill(self, testid: str, text: str) -> None:
        self.find(testid).fill(text)

    def expect(self, testid: str, condition: str) -> None:
        """Waits until the condition holds for the element, `e` in the expression."""
        with allure.step(f"Expect {testid}: {condition}"):
            self.page.wait_for_function(
                f"""() => {{ const e = document.querySelector('[data-testid="{testid}"]'); return {condition}; }}""",
                timeout=WAIT_MS)

    def expect_text(self, testid: str, text: str) -> None:
        self.expect(testid, f"!!e && e.textContent.trim() === {json.dumps(text)}")

    def expect_visible(self, testid: str, visible: bool = True) -> None:
        shown = "!!e && e.getClientRects().length > 0"
        self.expect(testid, shown if visible else f"!({shown})")

    def expect_cart_count(self, count: int) -> None:
        """The Cart link says its count in its name, as a screen reader reads it."""
        label = f"Cart, {count} item{'' if count == 1 else 's'}"
        self.expect("tab_cart", f"!!e && e.getAttribute('aria-label') === {json.dumps(label)}")

    def expect_disabled(self, testid: str) -> None:
        self.expect(testid, "!!e && e.disabled")

    def view_cart(self) -> "CartPage":
        self.click("tab_cart")
        self.expect_visible("cartList")
        return CartPage(self.page)

    def open_orders(self) -> "OrdersPage":
        self.click("tab_orders")
        return OrdersPage(self.page)


class CatalogPage(Page):
    def open(self, base_url: str) -> "CatalogPage":
        """The store as a new browser sees it: empty cart, no orders, no code used.
        SHOP_BUGS plants bugs by name (demo-app/shop/store.js), to see the tests fail."""
        bugs = os.environ.get("SHOP_BUGS")
        with allure.step("Open Morpho Market"):
            self.page.go(f"{base_url}shop/index.html" + (f"?bugs={bugs}" if bugs else ""))
        self.expect_visible("catalogList")
        return self

    def open_product(self, product: str, title: str) -> "ProductPage":
        with allure.step(f"Open {title}"):
            self.click(f"product_{product}")
            self.expect_text("productTitle", title)
        return ProductPage(self.page)


class ProductPage(Page):
    def add_to_cart(self, size: str | None = None, quantity: int = 1) -> None:
        with allure.step(f"Add {quantity} to the cart" + (f", size {size}" if size else "")):
            if size:
                self.click(f"size_{size}")
            self.raise_quantity(quantity)
            self.add()

    def raise_quantity(self, to: int) -> None:
        """From 1, which a product opens with."""
        for _ in range(to - 1):
            self.click("qtyPlus")
        self.expect_text("qtyValue", str(to))

    def expect_no_more(self) -> None:
        self.expect_disabled("qtyPlus")

    def add(self) -> None:
        self.click("addToCart")
        self.expect_visible("addedNotice")

    def back_to_catalog(self) -> CatalogPage:
        self.click("backBtn")
        self.expect_visible("catalogList")
        return CatalogPage(self.page)


class CartPage(Page):
    def apply_code(self, code: str) -> None:
        with allure.step(f"Apply the code {code}"):
            self.fill("codeField", code)
            self.click("applyCode")

    def expect_code_message(self, message: str) -> None:
        self.expect_text("codeMessage", message)

    def expect_total(self, amount: str) -> None:
        self.expect_text("sumTotal", amount)

    def expect_quantity(self, product: str, quantity: int) -> None:
        self.expect_text(f"lineQty_{product}", str(quantity))

    def expect_no_more(self, product: str) -> None:
        self.expect_disabled(f"linePlus_{product}")

    def remove_last(self, product: str) -> None:
        """Taking one from a line of one asks first."""
        self.click(f"lineMinus_{product}")
        self.click("removeConfirm")

    def expect_empty(self, message: str) -> None:
        self.expect_text("emptyCart", message)
        self.expect_visible("emptyCart")

    def checkout(self) -> "CheckoutPages":
        self.click("checkoutBtn")
        return CheckoutPages(self.page)


class CheckoutPages(Page):
    """Delivery, then the address, then payment."""

    def choose_delivery(self, method: str) -> None:
        with allure.step(f"Delivery: {method}"):
            self.click(f"ship_{method}")
            self.click("continueDelivery")

    def enter_address(self, to: dict) -> None:
        with allure.step(f"Ship to {to['name']}, {to['city']}, {to['state']}"):
            self._fill(name=to["name"], street=to["street"], city=to["city"])
            self.find("statePicker").select_option(to["state"])
            self._fill(zip=to["zip"], email=to["email"])
            self._continue()

    def pay_with(self, card: dict) -> "ReviewPage":
        with allure.step(f"Pay with the card ending {card['number'][-4:]}"):
            self._fill(cardNumber=card["number"], cardExpiry=card["expiry"], cardCvc=card["cvc"],
                             cardName=card["name"])
            self.click("continuePayment")
            self.expect_visible("placeOrder")
        return ReviewPage(self.page)

    def _fill(self, **fields: str) -> None:
        for name, text in fields.items():
            self.fill(f"field_{name}", text)

    def _continue(self) -> None:
        self.click("continueBtn")


class ReviewPage(Page):
    SUMMARY = {"merchandise": "sumMerch", "discount": "sumDiscount", "shipping": "sumShipping",
               "tax": "sumTax", "total": "sumTotal"}

    def expect_summary(self, **amounts: str) -> None:
        for name, amount in amounts.items():
            self.expect_text(self.SUMMARY[name], amount)

    def expect_payment_error(self, message: str) -> None:
        self.expect_text("paymentError", message)
        self.expect_visible("paymentError")

    def place_order(self) -> "ConfirmationPage":
        self.click("placeOrder")
        return ConfirmationPage(self.page)


class ConfirmationPage(Page):
    def expect_placed(self, number: str, total: str) -> None:
        self.expect_number(number)
        self.expect_text("confirmTotal", total)

    def expect_number(self, number: str) -> None:
        self.expect_text("orderNumber", f"Order {number} placed")

    def keep_shopping(self) -> CatalogPage:
        self.click("keepShopping")
        self.expect_visible("catalogList")
        return CatalogPage(self.page)


class OrdersPage(Page):
    def expect_only(self, number: str) -> None:
        self.expect_text("orderCount", "1 order")
        self.expect_visible(f"order_{number}")

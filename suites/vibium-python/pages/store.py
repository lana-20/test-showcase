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

    def search(self, text: str) -> None:
        with allure.step(f'Search for "{text}"'):
            self.fill("searchField", text)

    def expect_result_count(self, text: str) -> None:
        self.expect_text("resultCount", text)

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
            for _ in range(quantity - 1):
                self.click("qtyPlus")
            self.expect_text("qtyValue", str(quantity))
            self.click("addToCart")
            self.expect_visible("addedNotice")

    def back_to_catalog(self) -> CatalogPage:
        self.click("backBtn")
        self.expect_visible("catalogList")
        return CatalogPage(self.page)

    def view_cart(self) -> "CartPage":
        self.click("tab_cart")
        self.expect_visible("cartList")
        return CartPage(self.page)


class CartPage(Page):
    def apply_code(self, code: str) -> None:
        with allure.step(f"Apply the code {code}"):
            self.fill("codeField", code)
            self.click("applyCode")

    def expect_code_message(self, message: str) -> None:
        self.expect_text("codeMessage", message)

    def expect_no_discount(self) -> None:
        self.expect_visible("sumDiscount", False)

    def take_one_off(self, product: str) -> None:
        """Press the line's minus; at one left, the store asks first."""
        self.click(f"lineMinus_{product}")

    def expect_question(self, question: str) -> None:
        with allure.step(f'The store asks "{question}"'):
            self.page.find(role="dialog", text=question).wait_until("visible")

    def answer(self, button: str) -> None:
        """Cancel or Remove."""
        self.click({"Cancel": "removeCancel", "Remove": "removeConfirm"}[button])

    def expect_quantity(self, product: str, quantity: int) -> None:
        self.expect_text(f"lineQty_{product}", str(quantity))

    def expect_empty(self) -> None:
        self.expect_visible("emptyCart")
        self.expect("checkoutBtn", "e.disabled")
        self.expect_cart_count(0)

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

    def submit_address_with_only_zip(self, zip_code: str) -> None:
        with allure.step(f"Continue with only the ZIP code {zip_code}"):
            self._fill(zip=zip_code)
            self._continue()

    def expect_field_error(self, field: str, message: str) -> None:
        self.expect_text(f"error_{field}", message)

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

    def place_order(self) -> "ConfirmationPage":
        self.click("placeOrder")
        return ConfirmationPage(self.page)

    def expect_declined(self, message: str) -> None:
        self.expect_text("paymentError", message)


class ConfirmationPage(Page):
    def expect_placed(self, number: str, total: str) -> None:
        self.expect_text("orderNumber", f"Order {number} placed")
        self.expect_text("confirmTotal", total)


class OrdersPage(Page):
    def expect_only(self, number: str) -> None:
        self.expect_text("orderCount", "1 order")
        self.expect_visible(f"order_{number}")

    def expect_none(self) -> None:
        self.expect_visible("noOrders")

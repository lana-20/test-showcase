"""Screen objects for Morpho Market, the store under test. They own every
locator, so the tests read as a shopper's steps. Mobium waits for an element to
be there and enabled before it acts, and scrolls to one that is off screen. An
expect_ method waits until the app shows exactly that text."""

from __future__ import annotations

import allure

PACKAGE = "dev.mobium.shop"


def tid(test_id: str) -> str:
    return f"testid={test_id}"


class Screen:
    def __init__(self, device):
        self.device = device

    def expect_text(self, test_id: str, text: str, timeout_ms: int = 10000) -> None:
        self.device.wait_for(tid(test_id), condition="text", text=text, exact=True, timeout_ms=timeout_ms)

    def expect_cart_count(self, count: int) -> None:
        """The Cart tab says its count in its label, as a screen reader reads it."""
        self.device.wait_for(f'label="Cart, {count} item{"" if count == 1 else "s"}"')

    def expect_disabled(self, test_id: str) -> None:
        self.device.wait_for(tid(test_id), condition="disabled")

    def view_cart(self) -> "CartScreen":
        """The tab, not the notice's View cart: the notice leaves after a moment."""
        with allure.step("Open the cart"):
            self.device.tap(tid("tab_cart"))
            self.device.wait_for(tid("cartList"))
        return CartScreen(self.device)

    def open_orders(self) -> "OrdersScreen":
        with allure.step("Open Orders"):
            self.device.tap(tid("tab_orders"))
        return OrdersScreen(self.device)


class CatalogScreen(Screen):
    READY = tid("catalogList")

    def launch_fresh(self) -> "CatalogScreen":
        """The store as a fresh install shows it: empty cart, no orders, no code used."""
        with allure.step("Launch Morpho Market with its data cleared"):
            self.device.clear_data(PACKAGE)
            self.device.launch(PACKAGE)
        return self.wait_shown()

    def wait_shown(self) -> "CatalogScreen":
        self.device.wait_for(self.READY)
        return self
    def open_product(self, product: str) -> "ProductScreen":
        """Open a product by its id; Mobium scrolls the catalog to it."""
        with allure.step(f"Open {product}"):
            self.device.tap(tid(f"product_{product}"))
        return ProductScreen(self.device)


class ProductScreen(Screen):
    def expect_title(self, title: str) -> None:
        self.expect_text("productTitle", title)

    def add_to_cart(self, size: str | None = None, quantity: int = 1) -> "ProductScreen":
        with allure.step(f"Add {quantity} to the cart" + (f", size {size}" if size else "")):
            if size:
                self.device.tap(tid(f"size_{size}"))
            self.raise_quantity(quantity)
            self.add()
        return self

    def raise_quantity(self, to: int) -> None:
        """From 1, which a product opens with."""
        for _ in range(to - 1):
            self.device.tap(tid("qtyPlus"))
        self.expect_text("qtyValue", str(to))

    def expect_no_more(self) -> None:
        self.expect_disabled("qtyPlus")

    def add(self) -> None:
        self.device.tap(tid("addToCart"))
        self.device.wait_for(tid("addedNotice"))

    def back_to_catalog(self) -> CatalogScreen:
        with allure.step("Back to the catalog"):
            self.device.tap(tid("backBtn"))
        return CatalogScreen(self.device).wait_shown()


class CartScreen(Screen):
    def apply_code(self, code: str) -> None:
        with allure.step(f"Apply the code {code}"):
            self.device.fill(tid("codeField"), code)
            self.device.tap(tid("applyCode"))

    def expect_code_message(self, message: str) -> None:
        self.expect_text("codeMessage", message)

    def expect_total(self, amount: str) -> None:
        self.device.scroll_to(tid("sumTotal"))
        self.expect_text("sumTotal", amount)

    def expect_quantity(self, product: str, quantity: int) -> None:
        self.expect_text(f"lineQty_{product}", str(quantity))

    def expect_no_more(self, product: str) -> None:
        self.expect_disabled(f"linePlus_{product}")

    def remove_last(self, product: str) -> None:
        """Taking one from a line of one asks first."""
        self.device.tap(tid(f"lineMinus_{product}"))
        self.device.tap(tid("removeConfirm"))

    def expect_empty(self, message: str) -> None:
        self.expect_text("emptyCart", message)

    def checkout(self) -> "CheckoutScreens":
        with allure.step("Check out"):
            self.device.tap(tid("checkoutBtn"))
        return CheckoutScreens(self.device)


class CheckoutScreens(Screen):
    """Delivery, then the address, then payment."""

    def choose_delivery(self, method: str) -> None:
        """standard, express or pickup."""
        with allure.step(f"Delivery: {method}"):
            self.device.tap(tid(f"ship_{method}"))
            self.device.tap(tid("continueDelivery"))

    def enter_address(self, to: dict) -> None:
        with allure.step(f"Ship to {to['name']}, {to['city']}, {to['state']}"):
            self._fill(name=to["name"], street=to["street"], city=to["city"])
            self.device.tap(tid("statePicker"))
            self.device.tap(tid(f"state_{to['state']}"))
            self._fill(zip=to["zip"], email=to["email"])
            self._continue()

    def pay_with(self, card: dict) -> "ReviewScreen":
        with allure.step(f"Pay with the card ending {card['number'][-4:]}"):
            self._fill(cardNumber=card["number"], cardExpiry=card["expiry"], cardCvc=card["cvc"], cardName=card["name"])
            self.device.tap(tid("continuePayment"))
            self.device.wait_for(tid("placeOrder"))
        return ReviewScreen(self.device)

    def _fill(self, **fields: str) -> None:
        for name, text in fields.items():
            self.device.fill(tid(f"field_{name}"), text)

    def _continue(self) -> None:
        """The keyboard covers Continue on the long form, so put it away first."""
        self.device.keyboard(hide=True)
        self.device.tap(tid("continueBtn"))


class ReviewScreen(Screen):
    SUMMARY = {"merchandise": "sumMerch", "discount": "sumDiscount", "shipping": "sumShipping",
               "tax": "sumTax", "total": "sumTotal"}

    def expect_summary(self, **amounts: str) -> None:
        """Each amount by name, as the store prints it: total="$69.23"."""
        with allure.step("The order summary"):
            for name, amount in amounts.items():
                self.device.scroll_to(tid(self.SUMMARY[name]))
                self.expect_text(self.SUMMARY[name], amount)

    def expect_payment_error(self, message: str) -> None:
        self.expect_text("paymentError", message)

    def place_order(self) -> "ConfirmationScreen":
        with allure.step("Place the order"):
            self.device.tap(tid("placeOrder"))
        return ConfirmationScreen(self.device)


class ConfirmationScreen(Screen):
    def expect_placed(self, number: str, total: str) -> None:
        self.expect_number(number)
        self.expect_text("confirmTotal", total)

    def expect_number(self, number: str) -> None:
        """Placing takes a moment: wait, never sleep."""
        self.expect_text("orderNumber", f"Order {number} placed", timeout_ms=20000)

    def keep_shopping(self) -> CatalogScreen:
        """The catalog may open scrolled to where it was, so wait for the list, not a product."""
        self.device.tap(tid("keepShopping"))
        self.device.wait_for(tid("catalogList"))
        return CatalogScreen(self.device)


class OrdersScreen(Screen):

    def expect_only(self, number: str) -> None:
        self.expect_text("orderCount", "1 order")
        self.device.wait_for(tid(f"order_{number}"))

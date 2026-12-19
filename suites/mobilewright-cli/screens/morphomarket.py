"""Screen objects for Morpho Market, the store under test, over the
mobilewright-cli command line. They own every locator and command, so the tests
read as a shopper's steps.

The CLI acts on refs: `expect` waits for an element, `find` gives its ref, and
`tap` or `fill` takes the ref. An expect_ method waits until the app shows
exactly that text."""

from __future__ import annotations

import time

import allure

import android_device

from mobilewright_cli import PACKAGE, CliError, MobilewrightCli, adb

WAIT_MS = 10000


class Screen:
    def __init__(self, cli: MobilewrightCli):
        self.cli = cli

    # Android's "<app> isn't responding" dialog, which a CI emulator sometimes
    # raises over the app. The CLI has no dialog rules, so a wait that fails
    # looks for it, presses its Wait button, and waits once more.
    NOT_RESPONDING_WAIT = "android:id/aerr_wait"

    def expect(self, matcher: str, *locator: str, value: str | None = None, timeout_ms: int = WAIT_MS) -> None:
        # The value comes last, after --, so "-$6.40" is not read as an option.
        command = ("expect", *locator, "--timeout", str(timeout_ms), "--", matcher, *([] if value is None else [value]))
        try:
            self.cli.run(*command)
        except CliError:
            blocking = self.refs(self.NOT_RESPONDING_WAIT)
            if not blocking:
                raise
            with allure.step("An \"isn't responding\" dialog is up: press Wait"):
                self.cli.run("tap", blocking[0])
            self.cli.run(*command)

    def refs(self, test_id: str) -> list[str]:
        """The refs of the elements with this test ID now, without waiting."""
        try:
            found = self.cli.run("find", "--test-id", test_id)["result"]
        except CliError:
            return []
        return [f"{e['ref']}" for e in found]

    def enabled_ref(self, test_id: str) -> str:
        """Waits until the element is there and enabled, and returns its ref."""
        self.wait(test_id, "enabled")
        refs = self.refs(test_id)
        assert refs, f"{test_id} was enabled, then not found"
        return refs[0]

    def tap(self, test_id: str) -> None:
        with allure.step(f"Tap {test_id}"):
            self.cli.run("tap", self.enabled_ref(test_id))

    def fill(self, test_id: str, text: str) -> None:
        """Typing goes to the field that has the focus, so wait until that is this one."""
        with allure.step(f"Fill {test_id}"):
            ref = self.enabled_ref(test_id)
            self.cli.run("tap", ref)
            self.wait(test_id, "focused")
            self.cli.run("fill", ref, text)

    def wait(self, test_id: str, matcher: str = "visible") -> None:
        self.expect(matcher, "--test-id", test_id)

    def expect_text(self, test_id: str, text: str, timeout_ms: int = WAIT_MS) -> None:
        self.expect("text", "--test-id", test_id, value=text, timeout_ms=timeout_ms)

    def expect_cart_count(self, count: int) -> None:
        """The Cart tab says its count in its label, as a screen reader reads it."""
        self.expect("visible", "--label", f"Cart, {count} item{'' if count == 1 else 's'}")

    def open_orders(self) -> "OrdersScreen":
        self.tap("tab_orders")
        return OrdersScreen(self.cli)


class CatalogScreen(Screen):
    def launch_fresh(self) -> "CatalogScreen":
        """The store as a fresh install shows it: empty cart, no orders, no code used."""
        with allure.step("Launch Morpho Market with its data cleared"):
            adb("shell", "pm", "clear", PACKAGE)  # the CLI has no command for it
            self.cli.run("launch", PACKAGE)
        return self.wait_shown()

    def wait_shown(self) -> "CatalogScreen":
        self.wait("product_tee")  # a product, not only the list: the list is drawn
        return self

    def open_product(self, product: str) -> "ProductScreen":
        """Open a product by its id. The catalog draws only what is on screen, so
        swipe up it until the product is there."""
        test_id = f"product_{product}"
        with allure.step(f"Scroll to {test_id}"):
            deadline = time.monotonic() + 30
            while not self.refs(test_id):
                assert time.monotonic() < deadline, f"{test_id} not reached in 30 s"
                self.cli.run("swipe", "up")
        self.tap(test_id)
        return ProductScreen(self.cli)

    def expect_products(self, *products: str) -> None:
        for product in products:
            self.wait(f"product_{product}")

    def tap_missing_button(self) -> None:
        """Tap a ref the session never gave, to see how the CLI refuses it."""
        self.cli.run("tap", "e9999")

    def expect_missing_button(self) -> None:
        self.expect("visible", "--test-id", "noSuchButton", timeout_ms=1000)

    def screenshot(self, path: str) -> None:
        self.cli.run("screenshot", "-o", path)


class ProductScreen(Screen):
    def expect_title(self, title: str) -> None:
        self.expect_text("productTitle", title)

    def add_to_cart(self, size: str | None = None, quantity: int = 1) -> "ProductScreen":
        with allure.step(f"Add {quantity} to the cart" + (f", size {size}" if size else "")):
            if size:
                self.tap(f"size_{size}")
            for _ in range(quantity - 1):
                self.tap("qtyPlus")
            self.expect_text("qtyValue", str(quantity))
            self.tap("addToCart")
            self.wait("addedNotice")
        return self

    def back_to_catalog(self) -> CatalogScreen:
        self.tap("backBtn")
        return CatalogScreen(self.cli).wait_shown()

    def view_cart(self) -> "CartScreen":
        """The tab, not the notice's View cart: the notice leaves after a moment."""
        self.tap("tab_cart")
        self.wait("cartList")
        return CartScreen(self.cli)


class CartScreen(Screen):
    def apply_code(self, code: str) -> None:
        with allure.step(f"Apply the code {code}"):
            self.fill("codeField", code)
            self.tap("applyCode")
            android_device.wait_until_keyboard_gone()  # Apply closes it, and it covers Checkout

    def expect_code_message(self, message: str) -> None:
        self.expect_text("codeMessage", message)

    def expect_no_discount(self) -> None:
        self.wait("sumDiscount", "hidden")

    def take_one_off(self, product: str) -> None:
        """Press the line's minus; at one left, the store asks first."""
        self.tap(f"lineMinus_{product}")

    def expect_question(self, question: str) -> None:
        self.expect("visible", "--text", question)

    def answer(self, button: str) -> None:
        """Cancel or Remove."""
        self.tap({"Cancel": "removeCancel", "Remove": "removeConfirm"}[button])

    def expect_quantity(self, product: str, quantity: int) -> None:
        self.expect_text(f"lineQty_{product}", str(quantity))

    def expect_empty(self) -> None:
        self.wait("emptyCart")
        self.wait("checkoutBtn", "disabled")

    def checkout(self) -> "CheckoutScreens":
        self.tap("checkoutBtn")
        return CheckoutScreens(self.cli)


class CheckoutScreens(Screen):
    """Delivery, then the address, then payment."""

    def choose_delivery(self, method: str) -> None:
        """standard, express or pickup."""
        with allure.step(f"Delivery: {method}"):
            self.tap(f"ship_{method}")
            self.tap("continueDelivery")

    def enter_address(self, to: dict) -> None:
        with allure.step(f"Ship to {to['name']}, {to['city']}, {to['state']}"):
            self._fill(name=to["name"], street=to["street"], city=to["city"])
            self.tap("statePicker")
            self.tap(f"state_{to['state']}")
            self._fill(zip=to["zip"], email=to["email"])
            self._continue()

    def submit_address_with_only_zip(self, zip_code: str) -> None:
        with allure.step(f"Continue with only the ZIP code {zip_code}"):
            self._fill(zip=zip_code)
            self._continue()

    def expect_field_error(self, field: str, message: str) -> None:
        self.expect_text(f"error_{field}", message)

    def pay_with(self, card: dict) -> "ReviewScreen":
        with allure.step(f"Pay with the card ending {card['number'][-4:]}"):
            self._fill(cardNumber=card["number"], cardExpiry=card["expiry"], cardCvc=card["cvc"],
                       cardName=card["name"])
            self.tap("continuePayment")
            self.wait("placeOrder")
        return ReviewScreen(self.cli)

    def _fill(self, **fields: str) -> None:
        for name, text in fields.items():
            self.fill(f"field_{name}", text)

    def _continue(self) -> None:
        """The keyboard covers Continue on the long form, so Back puts it away first."""
        self.cli.run("button", "BACK")
        android_device.wait_until_keyboard_gone()
        self.tap("continueBtn")


class ReviewScreen(Screen):
    SUMMARY = {"merchandise": "sumMerch", "discount": "sumDiscount", "shipping": "sumShipping",
               "tax": "sumTax", "total": "sumTotal"}

    def expect_summary(self, **amounts: str) -> None:
        """Each amount by name, as the store prints it: total="$69.23"."""
        for name, amount in amounts.items():
            self.expect_text(self.SUMMARY[name], amount)

    def place_order(self) -> "ConfirmationScreen":
        self.tap("placeOrder")
        return ConfirmationScreen(self.cli)


class ConfirmationScreen(Screen):
    def expect_placed(self, number: str, total: str) -> None:
        """Placing takes a moment: wait, never sleep."""
        self.expect_text("orderNumber", f"Order {number} placed", timeout_ms=20000)
        self.expect_text("confirmTotal", total)


class OrdersScreen(Screen):
    def expect_only(self, number: str) -> None:
        self.expect_text("orderCount", "1 order")
        self.wait(f"order_{number}")

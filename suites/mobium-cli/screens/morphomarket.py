"""Screen objects for Morpho Market, the store under test, over the Mobium
command line. They own every locator and command, so the tests read as a
shopper's steps. Mobium waits for an element to be there and enabled before it
acts, and scrolls to one that is off screen. An expect_ method waits until the
app shows exactly that text."""

from __future__ import annotations

import allure

from mobium_cli import Mobium

PACKAGE = "dev.mobium.shop"


def tid(test_id: str) -> str:
    return f"testid={test_id}"


class Screen:
    def __init__(self, cli: Mobium):
        self.cli = cli

    def tap(self, test_id: str) -> None:
        self.cli.run("tap", tid(test_id))

    def wait(self, test_id: str, *condition: str) -> None:
        self.cli.run("wait", tid(test_id), *condition)

    def expect_text(self, test_id: str, text: str, timeout: str = "10s") -> None:
        self.wait(test_id, "--for", "text", "--text", text, "--exact", "--timeout", timeout)

    def expect_cart_count(self, count: int) -> None:
        """The Cart tab says its count in its label, as a screen reader reads it."""
        self.cli.run("wait", f'label="Cart, {count} item{"" if count == 1 else "s"}"')

    def expect_disabled(self, test_id: str) -> None:
        self.wait(test_id, "--for", "disabled")

    def view_cart(self) -> "CartScreen":
        """The tab, not the notice's View cart: the notice leaves after a moment."""
        self.tap("tab_cart")
        self.wait("cartList")
        return CartScreen(self.cli)

    def open_orders(self) -> "OrdersScreen":
        self.tap("tab_orders")
        return OrdersScreen(self.cli)


class CatalogScreen(Screen):
    READY = "catalogList"

    def launch_fresh(self) -> "CatalogScreen":
        """The store as a fresh install shows it: empty cart, no orders, no code used."""
        with allure.step("Launch Morpho Market with its data cleared"):
            self.cli.run("clear-data", PACKAGE)
            self.cli.run("launch", PACKAGE)
        return self.wait_shown()

    def wait_shown(self) -> "CatalogScreen":
        self.wait(self.READY)
        return self
    def open_product(self, product: str) -> "ProductScreen":
        """Open a product by its id; Mobium scrolls the catalog to it."""
        self.tap(f"product_{product}")
        return ProductScreen(self.cli)


class ProductScreen(Screen):
    def expect_title(self, title: str) -> None:
        self.expect_text("productTitle", title)

    def add_to_cart(self, size: str | None = None, quantity: int = 1) -> "ProductScreen":
        with allure.step(f"Add {quantity} to the cart" + (f", size {size}" if size else "")):
            if size:
                self.tap(f"size_{size}")
            self.raise_quantity(quantity)
            self.add()
        return self

    def raise_quantity(self, to: int) -> None:
        """From 1, which a product opens with."""
        for _ in range(to - 1):
            self.tap("qtyPlus")
        self.expect_text("qtyValue", str(to))

    def expect_no_more(self) -> None:
        self.expect_disabled("qtyPlus")

    def add(self) -> None:
        self.tap("addToCart")
        self.wait("addedNotice")

    def back_to_catalog(self) -> CatalogScreen:
        self.tap("backBtn")
        return CatalogScreen(self.cli).wait_shown()


class CartScreen(Screen):
    def apply_code(self, code: str) -> None:
        with allure.step(f"Apply the code {code}"):
            self.cli.run("fill", tid("codeField"), code)
            self.tap("applyCode")

    def expect_code_message(self, message: str) -> None:
        self.expect_text("codeMessage", message)

    def expect_total(self, amount: str) -> None:
        self.cli.run("scroll-to", tid("sumTotal"))
        self.expect_text("sumTotal", amount)

    def expect_quantity(self, product: str, quantity: int) -> None:
        self.expect_text(f"lineQty_{product}", str(quantity))

    def expect_no_more(self, product: str) -> None:
        self.expect_disabled(f"linePlus_{product}")

    def remove_last(self, product: str) -> None:
        """Taking one from a line of one asks first."""
        self.tap(f"lineMinus_{product}")
        self.tap("removeConfirm")

    def expect_empty(self, message: str) -> None:
        self.expect_text("emptyCart", message)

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

    def pay_with(self, card: dict) -> "ReviewScreen":
        with allure.step(f"Pay with the card ending {card['number'][-4:]}"):
            self._fill(cardNumber=card["number"], cardExpiry=card["expiry"], cardCvc=card["cvc"],
                       cardName=card["name"])
            self.tap("continuePayment")
            self.wait("placeOrder")
        return ReviewScreen(self.cli)

    def _fill(self, **fields: str) -> None:
        for name, text in fields.items():
            self.cli.run("fill", tid(f"field_{name}"), text)

    def _continue(self) -> None:
        """The keyboard covers Continue on the long form, so put it away first."""
        self.cli.run("keyboard", "--hide")
        self.tap("continueBtn")


class ReviewScreen(Screen):
    SUMMARY = {"merchandise": "sumMerch", "discount": "sumDiscount", "shipping": "sumShipping",
               "tax": "sumTax", "total": "sumTotal"}

    def expect_summary(self, **amounts: str) -> None:
        """Each amount by name, as the store prints it: total="$69.23"."""
        for name, amount in amounts.items():
            self.cli.run("scroll-to", tid(self.SUMMARY[name]))
            self.expect_text(self.SUMMARY[name], amount)

    def expect_payment_error(self, message: str) -> None:
        self.expect_text("paymentError", message)

    def place_order(self) -> "ConfirmationScreen":
        self.tap("placeOrder")
        return ConfirmationScreen(self.cli)


class ConfirmationScreen(Screen):
    def expect_placed(self, number: str, total: str) -> None:
        self.expect_number(number)
        self.expect_text("confirmTotal", total)

    def expect_number(self, number: str) -> None:
        """Placing takes a moment: wait, never sleep."""
        self.expect_text("orderNumber", f"Order {number} placed", timeout="20s")

    def keep_shopping(self) -> CatalogScreen:
        """The catalog may open scrolled to where it was, so wait for the list, not a product."""
        self.tap("keepShopping")
        self.wait("catalogList")
        return CatalogScreen(self.cli)


class OrdersScreen(Screen):
    def expect_only(self, number: str) -> None:
        self.expect_text("orderCount", "1 order")
        self.wait(f"order_{number}")

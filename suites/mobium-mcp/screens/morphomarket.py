"""Screen objects for Morpho Market, the store under test, over Mobium MCP tool
calls. They own every locator and tool call, so the app tests read as a
shopper's steps. Mobium waits for an element to be there and enabled before it
acts, and scrolls to one that is off screen. An expect_ method waits until the
app shows exactly that text."""

from __future__ import annotations

import time

import allure

from showcase_mcp import McpClient

PACKAGE = "dev.mobium.shop"


def tid(test_id: str) -> str:
    return f"testid={test_id}"


class Screen:
    def __init__(self, mcp: McpClient):
        self.mcp = mcp

    async def tap(self, test_id: str) -> None:
        await self.mcp.ok("app_tap", target=tid(test_id))

    async def wait_for(self, test_id: str, **condition) -> None:
        await self.mcp.ok("app_wait_for", target=tid(test_id), **condition)

    async def expect_text(self, test_id: str, text: str, timeout_ms: int = 10000) -> None:
        await self.wait_for(test_id, condition="text", text=text, exact=True, timeout_ms=timeout_ms)

    async def expect_cart_count(self, count: int) -> None:
        """The Cart tab says its count in its label, as a screen reader reads it."""
        await self.mcp.ok("app_wait_for", target=f'label="Cart, {count} item{"" if count == 1 else "s"}"')

    async def open_orders(self) -> "OrdersScreen":
        await self.tap("tab_orders")
        return OrdersScreen(self.mcp)


class CatalogScreen(Screen):
    READY = "catalogList"

    async def launch_fresh(self) -> "CatalogScreen":
        """The store as a fresh install shows it: empty cart, no orders, no code used."""
        with allure.step("Launch Morpho Market with its data cleared"):
            await self.mcp.ok("app_clear_data", app=PACKAGE)
            await self.mcp.ok("app_launch", app=PACKAGE)
        return await self.wait_shown()

    async def wait_shown(self) -> "CatalogScreen":
        await self.wait_for(self.READY)
        return self

    # Android's "<app> isn't responding" dialog. The session's dialog rule
    # presses Wait when an action or a wait meets it, but map only reads, so a
    # map can show the dialog alone. A wait for the app can succeed under the
    # dialog, so press its Wait button here and map again. An error from the
    # press is not the verdict, the next map is: the dialog closes by itself when
    # the app recovers, and a tap can report failure while the app still hangs.
    NOT_RESPONDING_WAIT = tid("android:id/aerr_wait")
    # Its buttons in app_map's text, the part this client reads.
    NOT_RESPONDING_BUTTONS = (" Close app (button)", " Wait (button)")

    async def map_lines(self, timeout_s: float = 30) -> list[str]:
        """Maps the catalog, answering a not-responding dialog the map shows."""
        deadline = time.monotonic() + timeout_s
        while True:
            lines = (await self.mcp.ok("app_map")).text.splitlines()
            blocked = all(any(line.endswith(b) for line in lines) for b in self.NOT_RESPONDING_BUTTONS)
            if not blocked or time.monotonic() > deadline:
                return lines
            with allure.step("The map shows an \"isn't responding\" dialog: press Wait"):
                # call, not ok: an error here is not the verdict.
                await self.mcp.call("app_tap", target=self.NOT_RESPONDING_WAIT)
                await self.mcp.call("app_wait_for", target=tid(self.READY))

    async def open_product(self, product: str) -> "ProductScreen":
        """Open a product by its id; Mobium scrolls the catalog to it."""
        await self.tap(f"product_{product}")
        return ProductScreen(self.mcp)


class ProductScreen(Screen):
    async def expect_title(self, title: str) -> None:
        await self.expect_text("productTitle", title)

    async def add_to_cart(self, size: str | None = None, quantity: int = 1) -> None:
        with allure.step(f"Add {quantity} to the cart" + (f", size {size}" if size else "")):
            if size:
                await self.tap(f"size_{size}")
            for _ in range(quantity - 1):
                await self.tap("qtyPlus")
            await self.expect_text("qtyValue", str(quantity))
            await self.tap("addToCart")
            await self.wait_for("addedNotice")

    async def back_to_catalog(self) -> CatalogScreen:
        await self.tap("backBtn")
        return await CatalogScreen(self.mcp).wait_shown()

    async def view_cart(self) -> "CartScreen":
        """The tab, not the notice's View cart: the notice leaves after a moment."""
        await self.tap("tab_cart")
        await self.wait_for("cartList")
        return CartScreen(self.mcp)


class CartScreen(Screen):
    async def apply_code(self, code: str) -> None:
        with allure.step(f"Apply the code {code}"):
            await self.mcp.ok("app_fill", target=tid("codeField"), text=code)
            await self.tap("applyCode")

    async def expect_code_message(self, message: str) -> None:
        await self.expect_text("codeMessage", message)

    async def expect_no_discount(self) -> None:
        await self.wait_for("sumDiscount", condition="hidden")

    async def take_one_off(self, product: str) -> str:
        """Press the line's minus; at one left, the store asks first. Returns the
        dialog as app_alert reports it: its text and its buttons."""
        with allure.step(f"Take one {product} off"):
            await self.tap(f"lineMinus_{product}")
            await self.wait_for("removeConfirm")
            return (await self.mcp.ok("app_alert")).text

    async def answer(self, button: str) -> None:
        await self.mcp.ok("app_alert", button=button)

    async def expect_quantity(self, product: str, quantity: int) -> None:
        await self.expect_text(f"lineQty_{product}", str(quantity))

    async def expect_empty(self) -> None:
        await self.wait_for("emptyCart")
        await self.wait_for("checkoutBtn", condition="disabled")

    async def checkout(self) -> "CheckoutScreens":
        await self.tap("checkoutBtn")
        return CheckoutScreens(self.mcp)


class CheckoutScreens(Screen):
    """Delivery, then the address, then payment."""

    async def choose_delivery(self, method: str) -> None:
        """standard, express or pickup."""
        with allure.step(f"Delivery: {method}"):
            await self.tap(f"ship_{method}")
            await self.tap("continueDelivery")

    async def enter_address(self, to: dict) -> None:
        with allure.step(f"Ship to {to['name']}, {to['city']}, {to['state']}"):
            await self._fill(name=to["name"], street=to["street"], city=to["city"])
            await self.tap("statePicker")
            await self.tap(f"state_{to['state']}")
            await self._fill(zip=to["zip"], email=to["email"])
            await self._continue()

    async def submit_address_with_only_zip(self, zip_code: str) -> None:
        with allure.step(f"Continue with only the ZIP code {zip_code}"):
            await self._fill(zip=zip_code)
            await self._continue()

    async def expect_field_error(self, field: str, message: str) -> None:
        await self.expect_text(f"error_{field}", message)

    async def pay_with(self, card: dict) -> "ReviewScreen":
        with allure.step(f"Pay with the card ending {card['number'][-4:]}"):
            await self._fill(cardNumber=card["number"], cardExpiry=card["expiry"], cardCvc=card["cvc"],
                             cardName=card["name"])
            await self.tap("continuePayment")
            await self.wait_for("placeOrder")
        return ReviewScreen(self.mcp)

    async def _fill(self, **fields: str) -> None:
        for name, text in fields.items():
            await self.mcp.ok("app_fill", target=tid(f"field_{name}"), text=text)

    async def _continue(self) -> None:
        """The keyboard covers Continue on the long form, so put it away first."""
        await self.mcp.ok("app_keyboard", hide=True)
        await self.tap("continueBtn")


class ReviewScreen(Screen):
    SUMMARY = {"merchandise": "sumMerch", "discount": "sumDiscount", "shipping": "sumShipping",
               "tax": "sumTax", "total": "sumTotal"}

    async def expect_summary(self, **amounts: str) -> None:
        """Each amount by name, as the store prints it: total="$69.23"."""
        for name, amount in amounts.items():
            await self.mcp.ok("app_scroll_to", target=tid(self.SUMMARY[name]))
            await self.expect_text(self.SUMMARY[name], amount)

    async def place_order(self) -> "ConfirmationScreen":
        await self.tap("placeOrder")
        return ConfirmationScreen(self.mcp)


class ConfirmationScreen(Screen):
    async def expect_placed(self, number: str, total: str) -> None:
        """Placing takes a moment: wait, never sleep."""
        await self.expect_text("orderNumber", f"Order {number} placed", timeout_ms=20000)
        await self.expect_text("confirmTotal", total)


class OrdersScreen(Screen):
    async def expect_only(self, number: str) -> None:
        await self.expect_text("orderCount", "1 order")
        await self.wait_for(f"order_{number}")

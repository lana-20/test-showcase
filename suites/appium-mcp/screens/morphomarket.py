"""Screen objects for Morpho Market, the store under test, over Appium MCP tool
calls. They own every locator and tool call, so the app tests read as a
shopper's steps.

The store's testIDs reach Android as bare resource-ids ("addToCart"), which
Appium's id strategy does not find (it looks for "<package>:id/addToCart"), so
elements are found with UiAutomator's resourceId(). appium_find_element does not
wait, so find() and the expect_ methods ask again until a deadline, like
WebDriverWait."""

from __future__ import annotations

import asyncio
import re
import time

import allure

from appium_mcp import PACKAGE, answer_not_responding
from showcase_mcp import McpClient

WAIT_S = 10
POLL_S = 0.25

_UUID = re.compile(r"elementId '([^']+)'")
# appium_get_text answers in a sentence: "Successfully got text <text> from element <id>."
_TEXT = re.compile(r"Successfully got text (.*) from element \S+\.$", re.S)

Locator = tuple[str, str]


def rid(resource_id: str) -> Locator:
    return "-android uiautomator", f'new UiSelector().resourceId("{resource_id}")'


def label(accessibility_label: str) -> Locator:
    return "accessibility id", accessibility_label


class Screen:
    def __init__(self, mcp: McpClient):
        self.mcp = mcp

    async def find(self, locator: Locator, timeout_s: float = WAIT_S) -> str:
        strategy, selector = locator
        with allure.step(f"Find {selector}"):
            deadline = time.monotonic() + timeout_s
            while True:
                found = await self.mcp.call("appium_find_element", strategy=strategy, selector=selector)
                if not found.is_error:
                    match = _UUID.search(found.text)
                    assert match, f"no element id in: {found.text}"
                    return match.group(1)
                if time.monotonic() > deadline:
                    raise AssertionError(f"{selector} not found in {timeout_s}s: {found.text}")
                # A not-responding dialog over the app hides everything under it.
                await answer_not_responding(self.mcp)
                await asyncio.sleep(POLL_S)

    async def tap(self, locator: Locator) -> None:
        await self.mcp.ok("appium_gesture", action="tap", elementUUID=await self.find(locator))

    async def scroll_to(self, locator: Locator) -> None:
        """Appium does not scroll to a target on its own: scroll the list down until it is there."""
        strategy, selector = locator
        await answer_not_responding(self.mcp)
        await self.mcp.ok("appium_gesture", action="scroll_to_element", strategy=strategy,
                          selector=selector, direction="down")

    async def text(self, locator: Locator) -> str:
        answer = (await self.mcp.ok("appium_get_text", elementUUID=await self.find(locator))).text
        match = _TEXT.search(answer)
        assert match, f"no text in: {answer}"
        return match.group(1)

    async def type(self, locator: Locator, text: str) -> None:
        await self.mcp.ok("appium_set_value", elementUUID=await self.find(locator), text=text)

    async def expect_text(self, test_id: str, expected: str, timeout_s: float = WAIT_S) -> None:
        """Wait until the element reads exactly `expected`, the way find() waits."""
        with allure.step(f'Wait for {test_id} to read "{expected}"'):
            deadline = time.monotonic() + timeout_s
            await self.find(rid(test_id), timeout_s)
            while (got := await self.text(rid(test_id))) != expected:
                assert time.monotonic() < deadline, f'{test_id} reads "{got}", not "{expected}", after {timeout_s}s'
                await asyncio.sleep(POLL_S)

    async def expect_cart_count(self, count: int) -> None:
        """The Cart tab says its count in its label, as a screen reader reads it."""
        await self.find(label(f"Cart, {count} item{'' if count == 1 else 's'}"))

    async def expect_disabled(self, test_id: str) -> None:
        await self.find(("-android uiautomator", f'new UiSelector().resourceId("{test_id}").enabled(false)'))

    async def view_cart(self) -> "CartScreen":
        """The tab, not the notice's View cart: the notice leaves after a moment."""
        await self.tap(rid("tab_cart"))
        await self.find(rid("cartList"))
        return CartScreen(self.mcp)

    async def open_orders(self) -> "OrdersScreen":
        await self.tap(rid("tab_orders"))
        return OrdersScreen(self.mcp)


class CatalogScreen(Screen):
    async def launch_fresh(self) -> "CatalogScreen":
        """The store as a fresh install shows it: empty cart, no orders, no code used."""
        with allure.step("Launch Morpho Market with its data cleared"):
            await self.mcp.ok("appium_app_lifecycle", action="clear", id=PACKAGE)
            await self.mcp.ok("appium_app_lifecycle", action="activate", id=PACKAGE)
        return await self.wait_shown()

    async def wait_shown(self) -> "CatalogScreen":
        """A product, not only the list: scroll_to only scrolls down, so on a
        list not drawn yet it would scroll past the rows near the top."""
        await self.find(rid("product_tee"))
        return self

    async def open_product(self, product: str) -> "ProductScreen":
        await self.scroll_to(rid(f"product_{product}"))
        await self.tap(rid(f"product_{product}"))
        return ProductScreen(self.mcp)


class ProductScreen(Screen):
    async def expect_title(self, title: str) -> None:
        await self.expect_text("productTitle", title)

    async def add_to_cart(self, size: str | None = None, quantity: int = 1) -> None:
        with allure.step(f"Add {quantity} to the cart" + (f", size {size}" if size else "")):
            if size:
                await self.tap(rid(f"size_{size}"))
            await self.raise_quantity(quantity)
            await self.add()

    async def raise_quantity(self, to: int) -> None:
        """From 1, which a product opens with."""
        for _ in range(to - 1):
            await self.tap(rid("qtyPlus"))
        await self.expect_text("qtyValue", str(to))

    async def expect_no_more(self) -> None:
        await self.expect_disabled("qtyPlus")

    async def add(self) -> None:
        await self.tap(rid("addToCart"))
        await self.find(rid("addedNotice"))

    async def back_to_catalog(self) -> CatalogScreen:
        await self.tap(rid("backBtn"))
        return await CatalogScreen(self.mcp).wait_shown()


class CartScreen(Screen):

    async def apply_code(self, code: str) -> None:
        with allure.step(f"Apply the code {code}"):
            await self.type(rid("codeField"), code)
            await self.tap(rid("applyCode"))

    async def expect_code_message(self, message: str) -> None:
        await self.expect_text("codeMessage", message)

    async def expect_total(self, amount: str) -> None:
        await self.scroll_to(rid("sumTotal"))
        await self.expect_text("sumTotal", amount)

    async def expect_quantity(self, product: str, quantity: int) -> None:
        await self.expect_text(f"lineQty_{product}", str(quantity))

    async def expect_no_more(self, product: str) -> None:
        await self.expect_disabled(f"linePlus_{product}")

    async def remove_last(self, product: str) -> None:
        """Taking one from a line of one asks first."""
        await self.tap(rid(f"lineMinus_{product}"))
        await self.tap(rid("removeConfirm"))

    async def expect_empty(self, message: str) -> None:
        await self.expect_text("emptyCart", message)

    async def checkout(self) -> "CheckoutScreens":
        await self.tap(rid("checkoutBtn"))
        return CheckoutScreens(self.mcp)


class CheckoutScreens(Screen):
    """Delivery, then the address, then payment."""

    async def choose_delivery(self, method: str) -> None:
        """standard, express or pickup."""
        with allure.step(f"Delivery: {method}"):
            await self.tap(rid(f"ship_{method}"))
            await self.tap(rid("continueDelivery"))

    async def enter_address(self, to: dict) -> None:
        with allure.step(f"Ship to {to['name']}, {to['city']}, {to['state']}"):
            await self._fill(name=to["name"], street=to["street"], city=to["city"])
            await self.tap(rid("statePicker"))
            await self.tap(rid(f"state_{to['state']}"))
            await self._fill(zip=to["zip"], email=to["email"])
            await self._continue()

    async def pay_with(self, card: dict) -> "ReviewScreen":
        with allure.step(f"Pay with the card ending {card['number'][-4:]}"):
            await self._fill(cardNumber=card["number"], cardExpiry=card["expiry"], cardCvc=card["cvc"],
                             cardName=card["name"])
            await self._hide_keyboard()
            await self.tap(rid("continuePayment"))
            await self.find(rid("placeOrder"))
        return ReviewScreen(self.mcp)

    async def _fill(self, **fields: str) -> None:
        for name, text in fields.items():
            await self.type(rid(f"field_{name}"), text)

    async def _hide_keyboard(self) -> None:
        await self.mcp.ok("appium_mobile_keyboard", action="hide")

    async def _continue(self) -> None:
        """The keyboard covers Continue on the long form, so put it away first."""
        await self._hide_keyboard()
        await self.tap(rid("continueBtn"))


class ReviewScreen(Screen):
    SUMMARY = {"merchandise": "sumMerch", "discount": "sumDiscount", "shipping": "sumShipping",
               "tax": "sumTax", "total": "sumTotal"}

    async def expect_summary(self, **amounts: str) -> None:
        """Each amount by name, as the store prints it: total="$69.23"."""
        for name, amount in amounts.items():
            await self.scroll_to(rid(self.SUMMARY[name]))
            await self.expect_text(self.SUMMARY[name], amount)

    async def expect_payment_error(self, message: str) -> None:
        await self.expect_text("paymentError", message)

    async def place_order(self) -> "ConfirmationScreen":
        await self.tap(rid("placeOrder"))
        return ConfirmationScreen(self.mcp)


class ConfirmationScreen(Screen):
    async def expect_placed(self, number: str, total: str) -> None:
        await self.expect_number(number)
        await self.expect_text("confirmTotal", total)

    async def expect_number(self, number: str) -> None:
        """Placing takes a moment: wait, never sleep."""
        await self.expect_text("orderNumber", f"Order {number} placed", timeout_s=20)

    async def keep_shopping(self) -> CatalogScreen:
        """The catalog may open scrolled to where it was, so wait for the list, not a product."""
        await self.tap(rid("keepShopping"))
        await self.find(rid("catalogList"))
        return CatalogScreen(self.mcp)


class OrdersScreen(Screen):
    async def expect_only(self, number: str) -> None:
        await self.expect_text("orderCount", "1 order")
        await self.find(rid(f"order_{number}"))

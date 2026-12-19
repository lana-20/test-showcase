"""Screen objects for Morpho Market, the store under test, over Mobilewright
MCP tool calls. They own every locator and tool call, so the app tests read as a
shopper's steps.

The server lists the elements on screen as lines of text, each with a ref, and
its tools neither wait nor assert. So find() and the expect_ methods list the
screen again until a deadline, like WebDriverWait, and act on the ref."""

from __future__ import annotations

import asyncio
import json
import re
import time
from dataclasses import dataclass, field

import allure

import android_device

from mobilewright_mcp import PACKAGE, device_name
from showcase_mcp import McpClient

WAIT_S = 10
POLL_S = 0.25

_ELEMENT = re.compile(r"^(@e\d+) (\S+)(.*)$")
_ATTRIBUTE = re.compile(r'(\w+)=("(?:[^"\\]|\\.)*")')


@dataclass(frozen=True)
class Element:
    """One line of mobile_list_elements_on_screen:
    @e19 TextView text="Logo Tee" id="productTitle" at=64,994 size=150x53 [focused] [disabled]"""

    ref: str
    attributes: dict[str, str] = field(hash=False)
    disabled: bool
    focused: bool

    @staticmethod
    def parse(line: str) -> "Element | None":
        match = _ELEMENT.match(line)
        if not match:
            return None
        ref, _, rest = match.groups()
        flags = _ATTRIBUTE.sub("", rest).split()
        return Element(ref, {k: json.loads(v) for k, v in _ATTRIBUTE.findall(rest)}, "disabled" in flags, "focused" in flags)

    def matches(self, **wanted: str) -> bool:
        return all(self.attributes.get(k) == v for k, v in wanted.items())


class Screen:
    def __init__(self, mcp: McpClient):
        self.mcp = mcp

    async def act(self, tool: str, **arguments) -> str:
        return (await self.mcp.ok(tool, device=device_name(), **arguments)).text

    async def elements(self) -> list[Element]:
        listed = await self.act("mobile_list_elements_on_screen")
        return [e for e in map(Element.parse, listed.splitlines()) if e]

    # Android's "<app> isn't responding" dialog, which a CI emulator sometimes
    # raises over the app. The server has no dialog rules, so a look that finds
    # the dialog presses its Wait button, and the caller looks again.
    NOT_RESPONDING_WAIT = "android:id/aerr_wait"

    async def look(self) -> list[Element]:
        elements = await self.elements()
        blocking = next((e for e in elements if e.matches(id=self.NOT_RESPONDING_WAIT)), None)
        if blocking:
            with allure.step("An \"isn't responding\" dialog is up: press Wait"):
                await self.act("mobile_click_on_screen_at_coordinates", ref=blocking.ref)
            return []
        return elements

    async def find(self, timeout_s: float = WAIT_S, disabled: bool | None = None, focused: bool = False,
                   **wanted: str) -> Element:
        """Waits for the element with these attributes; with `disabled` or `focused`, for that state too."""
        shown = " ".join(f'{k}="{v}"' for k, v in wanted.items())
        shown += {None: "", True: " disabled", False: " enabled"}[disabled] + (" focused" if focused else "")
        with allure.step(f"Wait for {shown}"):
            deadline = time.monotonic() + timeout_s
            while True:
                elements = await self.look()
                for element in elements:
                    if element.matches(**wanted) and disabled in (None, element.disabled) and element.focused >= focused:
                        return element
                if time.monotonic() > deadline:
                    test_id = wanted.get("id")
                    now = next((e.attributes for e in elements if e.attributes.get("id") == test_id), "not on screen")
                    raise AssertionError(f"{shown} not there after {timeout_s} s; {test_id or 'it'} is {now}")
                await asyncio.sleep(POLL_S)

    async def tap(self, test_id: str) -> None:
        with allure.step(f"Tap {test_id}"):
            element = await self.find(id=test_id, disabled=False)
            await self.act("mobile_click_on_screen_at_coordinates", ref=element.ref)

    async def fill(self, test_id: str, text: str) -> None:
        """mobile_fill_text types into the field that has the focus, so tap this one
        and wait until that is so."""
        with allure.step(f"Fill {test_id}"):
            await self.tap(test_id)
            await self.find(id=test_id, focused=True)
            await self.act("mobile_fill_text", text=text)

    async def wait_for(self, test_id: str) -> None:
        await self.find(id=test_id)

    async def expect_text(self, test_id: str, text: str, timeout_s: float = WAIT_S) -> None:
        await self.find(timeout_s, id=test_id, text=text)

    async def expect_gone(self, test_id: str) -> None:
        with allure.step(f"Wait for {test_id} to be gone"):
            deadline = time.monotonic() + WAIT_S
            while any(e.matches(id=test_id) for e in await self.elements()):
                assert time.monotonic() < deadline, f"{test_id} is still there after {WAIT_S} s"
                await asyncio.sleep(POLL_S)

    async def expect_cart_count(self, count: int) -> None:
        """The Cart tab says its count in its label, as a screen reader reads it."""
        await self.find(label=f"Cart, {count} item{'' if count == 1 else 's'}")

    async def open_orders(self) -> "OrdersScreen":
        await self.tap("tab_orders")
        return OrdersScreen(self.mcp)


class CatalogScreen(Screen):
    async def launch_fresh(self) -> "CatalogScreen":
        """The store as a fresh install shows it: empty cart, no orders, no code used."""
        with allure.step("Launch Morpho Market with its data cleared"):
            await self.act("mobile_clear_app_data", packageName=PACKAGE)
            await self.act("mobile_launch_app", packageName=PACKAGE)
        return await self.wait_shown()

    async def wait_shown(self) -> "CatalogScreen":
        await self.wait_for("product_tee")  # a product, not only the list: the list is drawn
        return self

    async def open_product(self, product: str) -> "ProductScreen":
        """Open a product by its id. The catalog draws only what is on screen, so
        swipe up it until the product is there."""
        test_id = f"product_{product}"
        with allure.step(f"Scroll to {test_id}"):
            deadline = time.monotonic() + 30
            while not any(e.matches(id=test_id) for e in await self.look()):
                assert time.monotonic() < deadline, f"{test_id} not reached in 30 s"
                await self.act("mobile_swipe_on_screen", direction="up")
        await self.tap(test_id)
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
            await self.fill("codeField", code)
            await self.tap("applyCode")
            android_device.wait_until_keyboard_gone()  # Apply closes it, and it covers Checkout

    async def expect_code_message(self, message: str) -> None:
        await self.expect_text("codeMessage", message)

    async def expect_no_discount(self) -> None:
        await self.expect_gone("sumDiscount")

    async def take_one_off(self, product: str) -> str:
        """Press the line's minus; at one left, the store asks first. Returns what it asks."""
        with allure.step(f"Take one {product} off"):
            await self.tap(f"lineMinus_{product}")
            await self.wait_for("removeConfirm")
            texts = [e.attributes.get("text", "") for e in await self.elements()]
            return next(t for t in texts if t.startswith("Remove ") and t.endswith("?"))

    async def answer(self, button: str) -> None:
        """Cancel or Remove."""
        await self.tap({"Cancel": "removeCancel", "Remove": "removeConfirm"}[button])

    async def expect_quantity(self, product: str, quantity: int) -> None:
        await self.expect_text(f"lineQty_{product}", str(quantity))

    async def expect_empty(self) -> None:
        await self.wait_for("emptyCart")
        await self.find(id="checkoutBtn", disabled=True)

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
            await self._hide_keyboard()
            await self.tap("continuePayment")
            await self.wait_for("placeOrder")
        return ReviewScreen(self.mcp)

    async def _fill(self, **fields: str) -> None:
        for name, text in fields.items():
            await self.fill(f"field_{name}", text)

    async def _hide_keyboard(self) -> None:
        await self.act("mobile_press_button", button="BACK")
        android_device.wait_until_keyboard_gone()

    async def _continue(self) -> None:
        """The keyboard covers Continue on the long form, so Back puts it away first."""
        await self._hide_keyboard()
        await self.tap("continueBtn")


class ReviewScreen(Screen):
    SUMMARY = {"merchandise": "sumMerch", "discount": "sumDiscount", "shipping": "sumShipping",
               "tax": "sumTax", "total": "sumTotal"}

    async def expect_summary(self, **amounts: str) -> None:
        """Each amount by name, as the store prints it: total="$69.23"."""
        for name, amount in amounts.items():
            await self.expect_text(self.SUMMARY[name], amount)

    async def place_order(self) -> "ConfirmationScreen":
        await self.tap("placeOrder")
        return ConfirmationScreen(self.mcp)


class ConfirmationScreen(Screen):
    async def expect_placed(self, number: str, total: str) -> None:
        """Placing takes a moment: wait, never sleep."""
        await self.expect_text("orderNumber", f"Order {number} placed", timeout_s=20)
        await self.expect_text("confirmTotal", total)


class OrdersScreen(Screen):
    async def expect_only(self, number: str) -> None:
        await self.expect_text("orderCount", "1 order")
        await self.wait_for(f"order_{number}")

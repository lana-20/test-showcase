"""The purchase every suite makes, through the API: the same items, code, address
and card from suites/common/purchase.json, and the same receipt to the cent."""

import re

import allure

from answers import ok, shows
from store_api import PURCHASE

GIVEN, EXPECTED = PURCHASE["input"], PURCHASE["expected"]
TEE, MUG = GIVEN["items"]
# "-$6.40" on the page is 640 in the API: cents, and a discount has no sign.
AMOUNTS = {"currency": "USD", "giftCards": 0,
           **{line: int(re.sub(r"\D", "", text)) for line, text in EXPECTED["summary"].items()}}
ITEMS = [
    {"key": "tee_M", "product": "tee", "variant": "M", "name": "Logo Tee (M)", "quantity": 2, "unitPrice": 2400, "recipientEmail": None},
    {"key": "mug", "product": "mug", "variant": None, "name": "Wait For It Mug", "quantity": 1, "unitPrice": 1600, "recipientEmail": None},
]


@allure.epic("Morpho Market API")
@allure.feature("Purchase")
@allure.title("two tees and a mug are bought with a discount code")
def test_purchase(api):
    with allure.step("Given a signed-in customer has an empty cart"):
        assert ok(api.cart()) == {"items": [], "itemCount": 0, "code": None, "codeMessage": None,
                                  "delivery": None, "weightGrams": 0, "amounts": None}
    with allure.step("When 2 Logo Tees in size M are added to the cart"):
        ok(api.add(product=TEE["product"], variant=TEE["size"], quantity=TEE["quantity"]), 201)
    with allure.step("And 1 Wait For It Mug is added to the cart"):
        ok(api.add(product=MUG["product"], quantity=MUG["quantity"]), 201)
    with allure.step("Then the cart shows 3 items"):
        shows(ok(api.cart()), items=ITEMS, itemCount=EXPECTED["cartCount"])
    with allure.step("When the code WELCOME10 is applied"):
        shows(ok(api.apply_code(GIVEN["code"])), code=GIVEN["code"], codeMessage=EXPECTED["codeMessage"])
    with allure.step("And standard delivery to the address is chosen"):
        summary = ok(api.deliver(GIVEN["delivery"], GIVEN["address"]))
    with allure.step("Then every line of the order summary is right"):
        assert summary["amounts"] == AMOUNTS
    with allure.step("When the order is placed with the approved test card"):
        response = api.place_order(GIVEN["card"])
        order = ok(response, 201)
        assert response.headers["location"] == f"/api/orders/{order['id']}"
    with allure.step("Then the order is confirmed and the cart is empty"):
        assert re.fullmatch(r"[0-9a-f-]{36}", order["id"])
        assert re.fullmatch(r"\d{4}-\d\d-\d\dT[\d:.]+Z", order["placedAt"])
        # The whole order, so a field that shouldn't be there, such as the card, fails here.
        assert order == {
            "id": order["id"], "number": EXPECTED["orderNumber"], "placedAt": order["placedAt"], "items": ITEMS,
            "code": GIVEN["code"], "delivery": {"method": GIVEN["delivery"], "address": GIVEN["address"]}, "amounts": AMOUNTS,
        }
        shows(ok(api.cart()), items=[], itemCount=0, code=None, amounts=None)
    with allure.step("And the order is listed in Orders"):
        assert ok(api.orders()) == {"orders": [order]}
        assert ok(api.order(order["id"])) == order

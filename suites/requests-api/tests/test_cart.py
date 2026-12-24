"""The catalog and the cart: what they show, and what the cart refuses."""

import allure
import pytest

from answers import INVALID, ok, problem, shows
from store_api import ADDRESS, CASES

QUANTITY = {"quantity": "Enter a whole number from 1 to 10."}


@allure.title("a product shows its price, its stock and its variants")
def test_product(guest):
    products = ok(guest.products())["products"]
    assert len(products) == 13
    tee = ok(guest.product("tee"))
    assert tee in products
    assert tee == {
        "id": "tee", "name": "Logo Tee", "category": "apparel", "description": "The morpho on soft cotton. XXL is $2.00 more.",
        "price": 2400, "inStock": True,
        "variants": [{"id": size, "label": size, "price": 2600 if size == "XXL" else 2400, "inStock": True}
                     for size in ("XS", "S", "M", "L", "XL", "XXL")],
    }
    problem(guest.product("sock-puppet"), 404, "There is no such product.")


@pytest.mark.parametrize("case", CASES["refusedItems"], ids=lambda c: c["what"])
def test_refused_item(api, case):
    allure.dynamic.title(f"the cart refuses {case['what']}")
    problem(api.add(**case["item"]), 422, INVALID, case["errors"])
    assert ok(api.cart())["items"] == []


@allure.title("the cart refuses what is out of stock")
def test_out_of_stock(api):
    problem(api.add(product="beanie", quantity=1), 409, "That item is out of stock.")
    problem(api.add(product="hoodie", variant="XL", quantity=1), 409, "That item is out of stock.")
    ok(api.add(product="hoodie", variant="L", quantity=1), 201)


@allure.title("the cart holds at most 10 of an item, however they are added")
def test_ten_at_most(api):
    ok(api.add(product="mug", quantity=6), 201)
    problem(api.add(product="mug", quantity=5), 409, "The cart holds at most 10 of an item.")
    full = ok(api.add(product="mug", quantity=4), 201)
    assert [(i["key"], i["quantity"]) for i in full["items"]] == [("mug", 10)]
    assert full["itemCount"] == 10


@allure.title("a quantity can be changed and an item removed")
def test_change_and_remove(api):
    ok(api.add(product="mug", quantity=3), 201)
    ok(api.add(product="tee", variant="M", quantity=2), 201)
    assert ok(api.set_quantity("mug", 1))["itemCount"] == 3
    problem(api.set_quantity("mug", 0), 422, INVALID, QUANTITY)
    left = ok(api.remove("mug"))
    assert [(i["key"], i["quantity"]) for i in left["items"]] == [("tee_M", 2)]
    assert left["itemCount"] == 2
    problem(api.remove("mug"), 404, "That item isn't in the cart.")
    problem(api.set_quantity("mug", 1), 404, "That item isn't in the cart.")


@allure.title("a code applies once")
def test_code_once(api):
    ok(api.add(product="tee", variant="M", quantity=2), 201)
    ok(api.apply_code("WELCOME10"))
    problem(api.apply_code("WELCOME10"), 422, INVALID, {"code": "WELCOME10 is already applied."})
    problem(api.apply_code("SHIPFREE"), 422, INVALID, {"code": "Remove WELCOME10 to use another code."})
    assert ok(api.deliver("pickup", ADDRESS))["amounts"]["discount"] == 480
    without = ok(api.remove_code())
    assert (without["code"], without["amounts"]["discount"]) == (None, 0)


@allure.title("each refused code says why")
def test_refused_codes(api):
    problem(api.apply_code("WELCOME10"), 409, "The cart is empty.")
    ok(api.add(product="mug", quantity=1), 201)
    problem(api.apply_code(" "), 422, INVALID, {"code": "Enter a code."})
    problem(api.apply_code("NOPE"), 422, INVALID, {"code": "That code isn't valid."})
    problem(api.apply_code("EXPIRED20"), 422, INVALID, {"code": "That code has expired."})


@allure.title("a code comes off when the cart stops qualifying")
def test_code_comes_off(api):
    ok(api.add(product="mug", quantity=2), 201)
    ok(api.apply_code("MOBIUM5"))
    shows(ok(api.set_quantity("mug", 1)), code=None, codeMessage="Add $14.00 more to use this code.")


@allure.title("delivery needs a method and a whole address")
def test_delivery(api):
    problem(api.deliver("standard", ADDRESS), 409, "The cart is empty.")
    ok(api.add(product="mug", quantity=1), 201)
    problem(api.deliver("drone", ADDRESS), 422, INVALID, {"method": "Choose one of: standard, express, pickup."})
    problem(api.deliver("standard", {}), 422, INVALID, {
        "name": "Enter your name.", "street": "Enter a street address.", "city": "Enter a city.", "state": "Choose a state.",
        "zip": "Enter a 5-digit ZIP code.", "email": "Enter a valid email address."})
    for state in ("ZZ", "toString"):  # the second is a name every JavaScript object has
        problem(api.deliver("standard", {**ADDRESS, "state": state}), 422, INVALID, {"state": "Choose a state."})
    ok(api.deliver("pickup", {"name": ADDRESS["name"], "email": ADDRESS["email"]}))

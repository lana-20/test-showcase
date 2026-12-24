"""Morpho Market's own pricing cases (demo-app/shop/pricing-cases.json), priced by
the API. The file's other cases say what each planted bug does to a price; the
store's unit tests run those."""

import allure
import pytest

from answers import INVALID, ok, problem
from store_api import ADDRESS, PRICING

FIELDS = {"merch": "merchandise", "gift": "giftCards"}
CASES = [c for c in PRICING if "bugs" not in c and "times" not in c]


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["name"])
def test_price(api, case):
    allure.dynamic.title(f"price {case['name']}")
    for line in case["cart"]:
        # The cases name a phone case by its label; the API takes its id.
        variants = ok(api.product(line["id"]))["variants"]
        chosen = next((v["id"] for v in variants if line.get("variant") in (v["id"], v["label"])), None)
        gift = {"recipientEmail": "grace@example.com"} if line["id"] == "giftcard" else {}
        ok(api.add(product=line["id"], variant=chosen, quantity=line["qty"], **gift), 201)
    if "coupon" in case:
        response = api.apply_code(case["coupon"])
        if "coupon_error" in case["expect"]:
            problem(response, 422, INVALID, {"code": case["expect"]["coupon_error"]})
            return
        ok(response)
    cart = ok(api.deliver(case.get("method"), {**ADDRESS, "state": case.get("state", "CA")}))
    got = {f: cart["weightGrams"] if f == "grams" else cart["amounts"][FIELDS.get(f, f)] for f in case["expect"]}
    assert got == case["expect"]

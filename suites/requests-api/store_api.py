"""The store API as its tests use it: one method per endpoint. The methods send
and return; the tests decide what the answer should have been."""

from __future__ import annotations

import json
import pathlib
import uuid

import requests

REPO = pathlib.Path(__file__).resolve().parents[2]


def _load(path: str):
    return json.loads((REPO / path).read_text(encoding="utf-8"))


PURCHASE = _load("suites/common/purchase.json")  # the purchase every suite makes
CASES = _load("suites/common/api-cases.json")  # the requests every API suite makes
PRICING = _load("demo-app/shop/pricing-cases.json")  # Morpho Market's own pricing cases

ADDRESS = PURCHASE["input"]["address"]
CARD = PURCHASE["input"]["card"]


class StoreApi:
    def __init__(self, base_url: str, token: str | None = None):
        self.base_url = base_url
        self.token = token

    def signed_in_with(self, token: str) -> StoreApi:
        return StoreApi(self.base_url, token)

    def send(self, method: str, path: str, headers: dict | None = None, **body) -> requests.Response:
        auth = {"Authorization": f"Bearer {self.token}"} if self.token else {}
        return requests.request(method, f"{self.base_url}api/{path}", headers={**auth, **(headers or {})}, timeout=10, **body)

    def products(self): return self.send("GET", "products")
    def product(self, id): return self.send("GET", f"products/{id}")
    def register(self, email, password): return self.send("POST", "customers", json={"email": email, "password": password})
    def sign_in(self, email, password, **options): return self.send("POST", "sessions", json={"email": email, "password": password, **options})
    def sign_out(self): return self.send("DELETE", "sessions/current")
    def cart(self): return self.send("GET", "cart")
    def add(self, **item): return self.send("POST", "cart/items", json=item)
    def set_quantity(self, key, quantity): return self.send("PATCH", f"cart/items/{key}", json={"quantity": quantity})
    def remove(self, key): return self.send("DELETE", f"cart/items/{key}")
    def apply_code(self, code): return self.send("POST", "cart/code", json={"code": code})
    def remove_code(self): return self.send("DELETE", "cart/code")
    def deliver(self, method, address): return self.send("PUT", "cart/delivery", json={"method": method, "address": address})

    def place_order(self, card, key=None):
        return self.send("POST", "orders", headers={"Idempotency-Key": key or str(uuid.uuid4())}, json={"card": card})

    def orders(self): return self.send("GET", "orders")
    def order(self, id): return self.send("GET", f"orders/{id}")

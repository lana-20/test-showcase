"""Fixtures. Every test has a customer of its own, so none depends on another."""

import os
import uuid
from typing import NamedTuple

import pytest

from answers import ok
from store_api import ADDRESS, StoreApi


class Customer(NamedTuple):
    email: str
    password: str
    api: StoreApi


@pytest.fixture(scope="session")
def guest():
    """The API with nobody signed in. ci/run-requests-api.sh starts the store and sets DEMO_URL."""
    return StoreApi(os.environ["DEMO_URL"].rstrip("/") + "/")


@pytest.fixture
def new_customer(guest):
    """Registers and signs in a new customer."""
    def register():
        email, password = f"{uuid.uuid4()}@example.com", "correct horse battery"
        ok(guest.register(email, password), 201)
        token = ok(guest.sign_in(email, password), 201)["token"]
        return Customer(email, password, guest.signed_in_with(token))
    return register


@pytest.fixture
def customer(new_customer):
    return new_customer()


@pytest.fixture
def api(customer):
    """The API as a new customer, whose cart is empty."""
    return customer.api


@pytest.fixture
def ready_to_pay(api):
    """The API as a new customer with one mug in the cart and delivery chosen."""
    ok(api.add(product="mug", quantity=1), 201)
    ok(api.deliver("standard", ADDRESS))
    return api

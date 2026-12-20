"""The purchase, end to end, through Playwright MCP tool calls, as an agent would
make them. The test and the page objects are the ones every browser MCP suite
runs (suites/mcp-common); browser.py does each action with this server's tools."""

import allure

from purchase_test import test_two_tees_and_a_mug_are_bought_with_a_discount_code  # noqa: F401

pytestmark = [allure.epic("Playwright MCP server"), allure.feature("Purchase")]

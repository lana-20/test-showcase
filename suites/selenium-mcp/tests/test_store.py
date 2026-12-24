"""The suite's second shard: what a shopper meets around the purchase. The tests
and the page objects are in suites/mcp-common."""

import allure

from store_test import *  # noqa: F401,F403

pytestmark = [allure.epic("Selenium MCP server"), allure.feature("Around the purchase")]

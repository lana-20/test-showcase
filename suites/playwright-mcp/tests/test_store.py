"""What a shopper meets around the purchase. The tests and the page objects are the
ones every browser MCP suite runs (suites/mcp-common)."""

import allure

from store_test import *  # noqa: F401,F403

pytestmark = [allure.epic("Playwright MCP server"), allure.feature("Around the purchase")]

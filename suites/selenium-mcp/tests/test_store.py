"""What a shopper meets around the purchase, and on CI the suite's second shard. The
tests and the page objects are in suites/mcp-common."""

import allure

from store_test import *  # noqa: F401,F403

pytestmark = [allure.epic("Selenium MCP server"), allure.feature("Around the purchase")]

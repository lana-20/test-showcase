"""What a shopper meets around the purchase. The tests are the ones every Android MCP
suite runs (suites/android-common); the screen objects are this suite's."""

import allure

from app_store_mcp_test import *  # noqa: F401,F403

pytestmark = [allure.epic("Mobilewright MCP server"), allure.feature("Morpho Market: around the purchase")]

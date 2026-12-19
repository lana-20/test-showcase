"""Buy from Morpho Market through Playwright MCP tool calls, as an agent would. The
tests and the page objects are the ones every browser MCP suite runs
(suites/mcp-common); browser.py does each action with this server's tools."""

import allure

from store_tests import *  # noqa: F401,F403

pytestmark = [allure.epic("Playwright MCP server"), allure.feature("Morpho Market store")]

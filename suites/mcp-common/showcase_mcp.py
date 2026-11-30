"""A thin, test-friendly MCP client, shared by the MCP server suites.

The tests talk to an MCP server exactly the way an agent host does: they
spawn it over stdio, run the MCP handshake, list tools and call them. Every
tool call is an Allure step with the request and the response attached.

Each test starts its own server with `async with mcp_session(...)` and quits
it when the block ends. An async-with in the test, not a pytest fixture: the
MCP SDK's stdio transport must be entered and left in the same task."""

from __future__ import annotations

import base64
import contextlib
import json
import os
from dataclasses import dataclass
from typing import Any, AsyncIterator, Optional

import allure
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


@dataclass
class ToolResult:
    is_error: bool
    texts: list[str]
    images: list[bytes]

    @property
    def text(self) -> str:
        return "\n".join(self.texts)


class McpClient:
    def __init__(self, session: ClientSession, server_info: Any):
        self.session = session
        self.server_info = server_info

    async def tools(self) -> dict[str, Any]:
        with allure.step("tools/list"):
            listed = await self.session.list_tools()
            names = sorted(t.name for t in listed.tools)
            allure.attach("\n".join(names), name="tools", attachment_type=allure.attachment_type.TEXT)
            return {t.name: t for t in listed.tools}

    async def call(self, name: str, **arguments: Any) -> ToolResult:
        """Call a tool and return its result, error or not."""
        with allure.step(f"tools/call {name}"):
            return await self._call(name, arguments)

    async def _call(self, name: str, arguments: dict[str, Any]) -> ToolResult:
        allure.attach(json.dumps(arguments, indent=2), name="arguments",
                      attachment_type=allure.attachment_type.JSON)
        raw = await self.session.call_tool(name, arguments)
        texts, images = [], []
        for block in raw.content:
            if block.type == "text":
                texts.append(block.text)
            elif block.type == "image":
                images.append(base64.b64decode(block.data))
        result = ToolResult(bool(raw.is_error), texts, images)
        allure.attach(("ERROR: " if result.is_error else "") + result.text or "(no text)",
                      name="result", attachment_type=allure.attachment_type.TEXT)
        for i, png in enumerate(images):
            allure.attach(png, name=f"image {i + 1}", attachment_type=allure.attachment_type.PNG)
        return result

    async def ok(self, name: str, **arguments: Any) -> ToolResult:
        """Call a tool and fail the test, with the server's message, if it errors.
        The check runs inside the call's step, so the report marks that step failed."""
        with allure.step(f"tools/call {name}"):
            result = await self._call(name, arguments)
            assert not result.is_error, f"{name} failed: {result.text}"
            return result


@contextlib.asynccontextmanager
async def mcp_session(command: str, args: list[str], *, screenshot_tool: str,
                      stop_tool: Optional[str] = None,
                      screenshot_args: Optional[dict[str, Any]] = None) -> AsyncIterator[McpClient]:
    """See _mcp_session. The SDK's task group wraps an error from the test in
    an ExceptionGroup (two, nested); this re-raises the one error inside, so the report
    shows the real failure."""
    try:
        async with _mcp_session(command, args, screenshot_tool=screenshot_tool, stop_tool=stop_tool,
                                screenshot_args=screenshot_args) as client:
            yield client
    except BaseExceptionGroup as group:
        # The transport and the session each have a task group, so groups nest.
        inner: BaseException = group
        while isinstance(inner, BaseExceptionGroup) and len(inner.exceptions) == 1:
            inner = inner.exceptions[0]
        if inner is group:
            raise
        raise inner from None


@contextlib.asynccontextmanager
async def _mcp_session(command: str, args: list[str], *, screenshot_tool: str,
                       stop_tool: Optional[str] = None,
                       screenshot_args: Optional[dict[str, Any]] = None) -> AsyncIterator[McpClient]:
    """Start one MCP server for one test, and quit it when the block ends.

    On a failure, a screenshot is taken through the same session with
    `screenshot_tool`. On the way out, `stop_tool` (if any) closes the
    browser before the server process exits."""
    # The SDK starts servers with a minimal environment by default; pass ours on
    # so settings set in a CI image reach the server.
    params = StdioServerParameters(command=command, args=args, env=dict(os.environ))
    allure.dynamic.parameter("server", " ".join([os.path.basename(command), *args]))
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            with allure.step("Start the test's MCP session (server, handshake)"):
                init = await session.initialize()
            client = McpClient(session, init.server_info)
            try:
                yield client
            except BaseException:
                with contextlib.suppress(Exception):
                    shot = await session.call_tool(screenshot_tool, screenshot_args or {})
                    for block in shot.content:
                        if block.type == "image":
                            allure.attach(base64.b64decode(block.data), name="screenshot on failure",
                                          attachment_type=allure.attachment_type.PNG)
                raise
            finally:
                # Quit: close the browser; leaving the block ends the server process.
                with allure.step("Quit the test's MCP session"):
                    if stop_tool:
                        with contextlib.suppress(Exception):
                            await session.call_tool(stop_tool, {})

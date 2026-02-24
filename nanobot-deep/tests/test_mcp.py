"""Tests for MCP tool loader."""

from __future__ import annotations

from contextlib import AsyncExitStack

import pytest

from nanobot.config.schema import MCPServerConfig
from nanobot.tools.mcp import load_mcp_tools


def test_mcp_server_config_defaults():
    """MCPServerConfig should have sensible defaults."""
    cfg = MCPServerConfig()
    assert cfg.command == ""
    assert cfg.args == []
    assert cfg.env == {}
    assert cfg.url == ""
    assert cfg.headers == {}
    assert cfg.tool_timeout == 30


def test_mcp_server_config_stdio():
    """MCPServerConfig for stdio transport."""
    cfg = MCPServerConfig(command="npx", args=["-y", "@modelcontextprotocol/server-filesystem"])
    assert cfg.command == "npx"
    assert cfg.args == ["-y", "@modelcontextprotocol/server-filesystem"]


def test_mcp_server_config_http():
    """MCPServerConfig for HTTP transport."""
    cfg = MCPServerConfig(url="http://localhost:8080/mcp", headers={"Authorization": "Bearer token"})
    assert cfg.url == "http://localhost:8080/mcp"
    assert cfg.headers == {"Authorization": "Bearer token"}


def test_mcp_server_config_serialization():
    """MCPServerConfig should round-trip through JSON."""
    cfg = MCPServerConfig(
        command="python",
        args=["-m", "my_mcp_server"],
        env={"KEY": "val"},
        url="",
        headers={},
        tool_timeout=60,
    )
    data = cfg.model_dump()
    restored = MCPServerConfig(**data)
    assert restored == cfg


@pytest.mark.asyncio
async def test_load_mcp_tools_empty_servers():
    """Empty servers dict should return empty list."""
    stack = AsyncExitStack()
    async with stack:
        tools = await load_mcp_tools({}, stack)
        assert tools == []


@pytest.mark.asyncio
async def test_load_mcp_tools_no_mcp_package(monkeypatch):
    """Should return empty list if mcp package is not installed."""
    import nanobot.tools.mcp as mcp_module

    original_import = __builtins__.__import__ if hasattr(__builtins__, '__import__') else __import__

    def mock_import(name, *args, **kwargs):
        if name == "mcp" or name.startswith("mcp."):
            raise ImportError("mcp not installed")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr("builtins.__import__", mock_import)

    stack = AsyncExitStack()
    async with stack:
        tools = await load_mcp_tools(
            {"test": MCPServerConfig(command="echo")},
            stack,
        )
        assert tools == []

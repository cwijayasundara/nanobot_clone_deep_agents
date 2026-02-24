"""MCP (Model Context Protocol) server tool loader."""

from __future__ import annotations

import json
import logging
from contextlib import AsyncExitStack
from typing import Any

from langchain_core.tools import BaseTool, StructuredTool
from pydantic import BaseModel, Field, create_model

from nanobot.config.schema import MCPServerConfig

logger = logging.getLogger(__name__)


async def load_mcp_tools(
    servers: dict[str, MCPServerConfig],
    stack: AsyncExitStack,
) -> list[BaseTool]:
    """Load tools from configured MCP servers using persistent connections.

    Args:
        servers: Map of server name to config.
        stack: AsyncExitStack that keeps connections alive.

    Returns:
        List of LangChain tools wrapping MCP server tools.
    """
    if not servers:
        return []

    try:
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
    except ImportError:
        logger.warning("mcp package not installed, skipping MCP tools")
        return []

    tools: list[BaseTool] = []

    for name, srv in servers.items():
        try:
            session = await _connect_server(name, srv, stack)
            server_tools = await _load_server_tools(name, session, srv.tool_timeout)
            tools.extend(server_tools)
            logger.info("Loaded %d tools from MCP server '%s'", len(server_tools), name)
        except Exception:
            logger.exception("Failed to connect to MCP server '%s'", name)

    logger.info("Loaded %d total MCP tools from %d servers", len(tools), len(servers))
    return tools


async def _connect_server(
    name: str,
    srv: MCPServerConfig,
    stack: AsyncExitStack,
) -> Any:
    """Connect to a single MCP server, returning a ClientSession."""
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    if srv.url:
        # HTTP/SSE transport
        from mcp.client.streamable_http import streamablehttp_client

        transport = await stack.enter_async_context(
            streamablehttp_client(url=srv.url, headers=srv.headers)
        )
    elif srv.command:
        # Stdio transport
        params = StdioServerParameters(
            command=srv.command,
            args=srv.args,
            env=srv.env if srv.env else None,
        )
        transport = await stack.enter_async_context(stdio_client(params))
    else:
        raise ValueError(f"MCP server '{name}' must have either 'command' or 'url' set")

    read_stream, write_stream = transport[0], transport[1]
    session = await stack.enter_async_context(ClientSession(read_stream, write_stream))
    await session.initialize()
    return session


async def _load_server_tools(
    server_name: str,
    session: Any,
    timeout: int,
) -> list[BaseTool]:
    """List tools from an MCP session and wrap as LangChain StructuredTools."""
    result = await session.list_tools()
    tools: list[BaseTool] = []

    for tool_def in result.tools:
        tool = _wrap_mcp_tool(server_name, session, tool_def, timeout)
        tools.append(tool)

    return tools


def _wrap_mcp_tool(
    server_name: str,
    session: Any,
    tool_def: Any,
    timeout: int,
) -> StructuredTool:
    """Wrap a single MCP tool definition as a LangChain StructuredTool."""
    tool_name = tool_def.name
    description = tool_def.description or f"MCP tool '{tool_name}' from server '{server_name}'"

    # Build a Pydantic model from the JSON schema
    input_schema = tool_def.inputSchema or {}
    properties = input_schema.get("properties", {})
    required = set(input_schema.get("required", []))

    field_definitions: dict[str, Any] = {}
    for prop_name, prop_schema in properties.items():
        field_type = _json_type_to_python(prop_schema.get("type", "string"))
        field_desc = prop_schema.get("description", "")
        if prop_name in required:
            field_definitions[prop_name] = (field_type, Field(description=field_desc))
        else:
            default = prop_schema.get("default")
            field_definitions[prop_name] = (
                field_type,
                Field(default=default, description=field_desc),
            )

    if field_definitions:
        args_model = create_model(f"{tool_name}_Input", **field_definitions)
    else:
        args_model = create_model(f"{tool_name}_Input")

    async def call_tool(**kwargs: Any) -> str:
        result = await session.call_tool(tool_name, arguments=kwargs)
        if hasattr(result, "content"):
            parts = []
            for block in result.content:
                if hasattr(block, "text"):
                    parts.append(block.text)
                else:
                    parts.append(str(block))
            return "\n".join(parts) if parts else "Tool returned no content."
        return str(result)

    return StructuredTool.from_function(
        coroutine=call_tool,
        name=tool_name,
        description=description,
        args_schema=args_model,
    )


def _json_type_to_python(json_type: str) -> type:
    """Map JSON Schema type to Python type."""
    mapping = {
        "string": str,
        "integer": int,
        "number": float,
        "boolean": bool,
        "array": list,
        "object": dict,
    }
    return mapping.get(json_type, str)

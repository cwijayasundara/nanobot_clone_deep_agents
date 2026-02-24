"""Security middleware that blocks dangerous shell commands."""

from __future__ import annotations

import re
from collections.abc import Awaitable, Callable

from langchain.agents.middleware.types import AgentMiddleware, wrap_tool_call
from langchain_core.messages import ToolMessage
from langgraph.prebuilt.tool_node import ToolCallRequest
from langgraph.types import Command


def create_security_middleware(
    deny_patterns: list[str],
    restrict_to_workspace: bool = True,
    workspace: str | None = None,
) -> AgentMiddleware:
    """Create middleware that intercepts `execute` tool calls and blocks dangerous commands.

    Args:
        deny_patterns: Regex patterns for commands to block.
        restrict_to_workspace: Whether to warn about commands outside workspace.
        workspace: Workspace path for restriction checking.
    """
    compiled_patterns = [re.compile(p) for p in deny_patterns]

    @wrap_tool_call
    async def security_guard(
        request: ToolCallRequest,
        handler: Callable[[ToolCallRequest], Awaitable[ToolMessage | Command]],
    ) -> ToolMessage | Command:
        tool_name = request.tool_call.get("name", "")
        if tool_name != "execute":
            return await handler(request)

        command = request.tool_call.get("args", {}).get("command", "")

        # Check against deny patterns
        for pattern in compiled_patterns:
            if pattern.search(command):
                return ToolMessage(
                    content=f"BLOCKED: Command matches security deny pattern: {pattern.pattern}",
                    tool_call_id=request.tool_call["id"],
                )

        # Workspace restriction warning
        if restrict_to_workspace and workspace:
            if "cd /" in command and workspace not in command:
                return ToolMessage(
                    content=f"BLOCKED: Command navigates outside workspace ({workspace}). "
                    "Use absolute paths within the workspace.",
                    tool_call_id=request.tool_call["id"],
                )

        return await handler(request)

    return security_guard

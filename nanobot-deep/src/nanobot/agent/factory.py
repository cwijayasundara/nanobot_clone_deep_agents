"""Agent factory - creates the main Nanobot agent."""

from __future__ import annotations

import logging
from contextlib import AsyncExitStack
from pathlib import Path
from shutil import copytree

from deepagents import create_deep_agent
from deepagents.backends import LocalShellBackend
from langchain.agents.middleware.types import AgentMiddleware
from langchain_core.tools import BaseTool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph.state import CompiledStateGraph

from nanobot.agent.prompt import build_system_prompt
from nanobot.agent.subagents import get_default_subagents
from nanobot.config.provider import create_model
from nanobot.config.schema import NanobotConfig
from nanobot.middleware.persona import create_persona_middleware
from nanobot.middleware.security import create_security_middleware
from nanobot.services.cron import CronService
from nanobot.tools.brave_search import create_brave_search_tool
from nanobot.tools.cron_tool import create_cron_tool
from nanobot.tools.mcp import load_mcp_tools
from nanobot.tools.memory_tool import create_save_memory_tool
from nanobot.tools.web_fetch import create_web_fetch_tool

logger = logging.getLogger(__name__)

# Path to bundled workspace templates
_TEMPLATES_DIR = Path(__file__).resolve().parent.parent.parent.parent / "workspace"


def _ensure_workspace(workspace: str) -> Path:
    """Ensure workspace directory exists, copying templates if needed."""
    ws = Path(workspace)
    if not ws.exists():
        ws.mkdir(parents=True, exist_ok=True)
        if _TEMPLATES_DIR.exists():
            for f in _TEMPLATES_DIR.iterdir():
                if f.is_file():
                    (ws / f.name).write_text(f.read_text())
                elif f.is_dir():
                    dest = ws / f.name
                    if not dest.exists():
                        copytree(f, dest)
            logger.info("Initialized workspace from templates at %s", ws)
        else:
            logger.warning("No template directory found at %s", _TEMPLATES_DIR)

    # Ensure skills and memory dirs exist even if workspace already existed
    for subdir in ("skills", "memory"):
        src = _TEMPLATES_DIR / subdir
        dest = ws / subdir
        if src.exists() and not dest.exists():
            copytree(src, dest)

    return ws


async def create_nanobot_agent(
    config: NanobotConfig,
    cron_service: CronService | None = None,
) -> tuple[CompiledStateGraph, AsyncExitStack | None]:
    """Create the main Nanobot agent with all tools and middleware.

    Args:
        config: Nanobot configuration.
        cron_service: Optional CronService for cron tool integration.

    Returns:
        Tuple of (compiled LangGraph agent, MCP exit stack or None).
    """
    # 1. Ensure workspace exists
    workspace = _ensure_workspace(config.agent.workspace)

    # 2. Create the LLM
    model = create_model(config)

    # 3. Create backend (filesystem + shell)
    backend = LocalShellBackend(root_dir=str(workspace), inherit_env=True)

    # 4. Build custom tools
    tools: list[BaseTool] = []

    if config.tools.brave_api_key:
        tools.append(create_brave_search_tool(config.tools.brave_api_key))

    if cron_service is not None:
        tools.append(create_cron_tool(cron_service))

    # 4b. Web fetch tool (no API key needed)
    tools.append(create_web_fetch_tool())

    # 4c. Save memory tool
    tools.append(create_save_memory_tool(workspace))

    # 4d. Load MCP tools
    mcp_stack: AsyncExitStack | None = None
    if config.tools.mcp_servers:
        mcp_stack = AsyncExitStack()
        await mcp_stack.__aenter__()
        mcp_tools = await load_mcp_tools(config.tools.mcp_servers, mcp_stack)
        tools.extend(mcp_tools)

    # 5. Build middleware
    middleware: list[AgentMiddleware] = [create_persona_middleware(workspace)]

    security = create_security_middleware(
        deny_patterns=config.tools.exec_deny_patterns,
        restrict_to_workspace=config.tools.restrict_to_workspace,
        workspace=str(workspace),
    )
    middleware.append(security)

    # 6. Build system prompt
    system_prompt = build_system_prompt(workspace)

    # 7. Checkpointer for session persistence
    checkpointer = InMemorySaver()

    # 8. Memory sources
    memory_sources = ["/AGENTS.md", "/memory/MEMORY.md"]

    # 9. Create the agent
    agent = create_deep_agent(
        model=model,
        tools=tools,
        system_prompt=system_prompt,
        middleware=middleware,
        subagents=get_default_subagents(),
        skills=["/skills/"],
        memory=memory_sources,
        backend=backend,
        checkpointer=checkpointer,
        name="nanobot",
    )

    return agent, mcp_stack

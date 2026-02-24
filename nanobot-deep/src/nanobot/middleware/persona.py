"""Dynamic prompt middleware that loads persona files on every model call."""

from __future__ import annotations

from pathlib import Path

from langchain.agents.middleware.types import AgentMiddleware, ModelRequest, dynamic_prompt

from nanobot.agent.prompt import build_system_prompt


def create_persona_middleware(workspace: str | Path) -> AgentMiddleware:
    """Create a @dynamic_prompt middleware that reads persona files from workspace.

    The workspace path is captured in the closure so we don't depend on
    runtime.context (which requires a typed Context dataclass).
    """
    workspace_path = str(workspace)

    @dynamic_prompt
    def persona_prompt(request: ModelRequest) -> str:
        """Load persona content from workspace and return as system prompt."""
        base_persona = build_system_prompt(workspace_path)

        # Append any existing system prompt content (e.g., from create_deep_agent base prompt)
        existing = request.system_message
        if existing and isinstance(existing.content, str) and existing.content.strip():
            return f"{base_persona}\n\n{existing.content}"

        return base_persona

    return persona_prompt

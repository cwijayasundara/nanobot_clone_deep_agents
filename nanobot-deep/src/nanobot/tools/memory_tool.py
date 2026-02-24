"""Persistent memory tool - save facts and conversation history."""

from __future__ import annotations

import logging
from pathlib import Path

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class SaveMemoryInput(BaseModel):
    """Input for save_memory tool."""

    history_entry: str = Field(
        description="Timestamped summary to append to HISTORY.md, e.g. '[2025-01-15 14:30] User asked about Python decorators'",
    )
    memory_update: str | None = Field(
        default=None,
        description="Full updated MEMORY.md content. If provided, overwrites the entire file. Keep it concise and organized by topic.",
    )


async def _save_memory(
    history_entry: str,
    memory_update: str | None = None,
    *,
    workspace: Path,
) -> str:
    """Save a history entry and optionally update long-term memory.

    Args:
        history_entry: Timestamped log line appended to HISTORY.md.
        memory_update: If provided, replaces MEMORY.md entirely.
        workspace: Path to the workspace directory.

    Returns:
        Confirmation message.
    """
    memory_dir = workspace / "memory"
    memory_dir.mkdir(parents=True, exist_ok=True)

    # Append to HISTORY.md
    history_path = memory_dir / "HISTORY.md"
    if not history_path.exists():
        history_path.write_text("# History\n\n")

    with history_path.open("a") as f:
        f.write(f"{history_entry}\n")

    result = f"History entry saved to {history_path.name}."

    # Overwrite MEMORY.md if update provided
    if memory_update is not None:
        memory_path = memory_dir / "MEMORY.md"
        memory_path.write_text(memory_update)
        result += f" Memory updated in {memory_path.name}."

    logger.info("Memory saved: history=%s, memory_updated=%s", history_entry[:50], memory_update is not None)
    return result


def create_save_memory_tool(workspace: Path) -> StructuredTool:
    """Create a save_memory tool bound to a workspace directory."""
    workspace = Path(workspace)

    async def save_memory(
        history_entry: str,
        memory_update: str | None = None,
    ) -> str:
        return await _save_memory(
            history_entry,
            memory_update,
            workspace=workspace,
        )

    return StructuredTool.from_function(
        coroutine=save_memory,
        name="save_memory",
        description=(
            "Save important information to persistent memory. "
            "Always provide a history_entry (timestamped summary). "
            "Optionally provide memory_update to replace the long-term MEMORY.md file."
        ),
        args_schema=SaveMemoryInput,
    )

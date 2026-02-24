"""Tests for persistent memory tool."""

from __future__ import annotations

from pathlib import Path

import pytest

from nanobot.tools.memory_tool import SaveMemoryInput, _save_memory, create_save_memory_tool


@pytest.fixture
def mem_workspace(tmp_path: Path) -> Path:
    """Create a temporary workspace for memory tests."""
    ws = tmp_path / "workspace"
    ws.mkdir()
    return ws


def test_save_memory_input_defaults():
    """SaveMemoryInput should require history_entry, memory_update optional."""
    inp = SaveMemoryInput(history_entry="[2025-01-15 14:30] Test entry")
    assert inp.history_entry == "[2025-01-15 14:30] Test entry"
    assert inp.memory_update is None


def test_save_memory_tool_schema():
    """Tool should have correct name and input schema."""
    tool = create_save_memory_tool(Path("/tmp/test"))
    assert tool.name == "save_memory"
    assert "history_entry" in tool.args_schema.model_fields
    assert "memory_update" in tool.args_schema.model_fields


@pytest.mark.asyncio
async def test_save_memory_appends_history(mem_workspace: Path):
    """save_memory should append to HISTORY.md."""
    result = await _save_memory(
        "[2025-01-15 14:30] First entry",
        workspace=mem_workspace,
    )
    assert "History entry saved" in result

    history = (mem_workspace / "memory" / "HISTORY.md").read_text()
    assert "[2025-01-15 14:30] First entry" in history

    # Append another entry
    await _save_memory("[2025-01-15 15:00] Second entry", workspace=mem_workspace)
    history = (mem_workspace / "memory" / "HISTORY.md").read_text()
    assert "First entry" in history
    assert "Second entry" in history


@pytest.mark.asyncio
async def test_save_memory_updates_memory_md(mem_workspace: Path):
    """save_memory with memory_update should overwrite MEMORY.md."""
    result = await _save_memory(
        "[2025-01-15 14:30] Learned user preference",
        memory_update="# Memory\n\n- User prefers Python\n",
        workspace=mem_workspace,
    )
    assert "Memory updated" in result

    memory = (mem_workspace / "memory" / "MEMORY.md").read_text()
    assert "User prefers Python" in memory


@pytest.mark.asyncio
async def test_save_memory_creates_dir_if_missing(mem_workspace: Path):
    """save_memory should create memory/ dir if it doesn't exist."""
    memory_dir = mem_workspace / "memory"
    assert not memory_dir.exists()

    await _save_memory("[2025-01-15 14:30] Test", workspace=mem_workspace)
    assert memory_dir.exists()
    assert (memory_dir / "HISTORY.md").exists()


@pytest.mark.asyncio
async def test_save_memory_no_memory_update(mem_workspace: Path):
    """save_memory without memory_update should not create/modify MEMORY.md."""
    await _save_memory("[2025-01-15 14:30] Just history", workspace=mem_workspace)
    memory_path = mem_workspace / "memory" / "MEMORY.md"
    assert not memory_path.exists()

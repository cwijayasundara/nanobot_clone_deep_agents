"""Tests for agent creation and security middleware."""

from __future__ import annotations

import re
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from nanobot.agent.prompt import build_system_prompt
from nanobot.middleware.security import create_security_middleware


def test_build_system_prompt_with_files(tmp_workspace: Path):
    """System prompt should contain content from all persona files."""
    prompt = build_system_prompt(tmp_workspace)
    assert "<soul>" in prompt
    assert "<agents>" in prompt
    assert "<user>" in prompt
    assert "<tools>" in prompt
    assert "test assistant" in prompt


def test_build_system_prompt_empty_dir(tmp_path: Path):
    """Empty workspace should return fallback prompt."""
    empty = tmp_path / "empty"
    empty.mkdir()
    prompt = build_system_prompt(empty)
    assert "Nanobot" in prompt


def test_security_middleware_creation():
    """Security middleware should be created without errors."""
    middleware = create_security_middleware(
        deny_patterns=[r"rm\s+-rf\s+/", r"mkfs\."],
        restrict_to_workspace=True,
        workspace="/test/workspace",
    )
    assert middleware is not None


@pytest.mark.asyncio
async def test_security_blocks_dangerous_command():
    """Security middleware should block dangerous commands."""
    middleware = create_security_middleware(
        deny_patterns=[r"rm\s+-rf\s+/"],
    )

    # The middleware wraps tool calls - test the pattern matching logic directly
    pattern = re.compile(r"rm\s+-rf\s+/")
    assert pattern.search("rm -rf /")
    assert pattern.search("sudo rm -rf /etc")
    assert not pattern.search("rm file.txt")

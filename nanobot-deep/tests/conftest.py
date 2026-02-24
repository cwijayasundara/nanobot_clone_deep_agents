"""Shared fixtures for Nanobot tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from nanobot.config.schema import NanobotConfig


@pytest.fixture
def tmp_workspace(tmp_path: Path) -> Path:
    """Create a temporary workspace with persona files."""
    ws = tmp_path / "workspace"
    ws.mkdir()
    (ws / "AGENTS.md").write_text("# Memory\n- Test user prefers Python")
    (ws / "SOUL.md").write_text("# Soul\nYou are a test assistant.")
    (ws / "USER.md").write_text("# User\nName: Tester")
    (ws / "TOOLS.md").write_text("# Tools\nUse built-in tools.")
    (ws / "HEARTBEAT.md").write_text("")
    return ws


@pytest.fixture
def config(tmp_path: Path, tmp_workspace: Path) -> NanobotConfig:
    """Create a NanobotConfig pointing to temp paths."""
    return NanobotConfig(
        agent={"workspace": str(tmp_workspace)},
        cron={"jobs_path": str(tmp_path / "cron" / "jobs.json")},
    )

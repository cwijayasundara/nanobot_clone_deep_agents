"""Tests for config loading, saving, and roundtrip."""

from __future__ import annotations

import json
from pathlib import Path

from nanobot.config.schema import NanobotConfig, load_config, save_config


def test_default_config_values():
    """Default config should have sane defaults."""
    config = NanobotConfig()
    assert config.agent.model == "ollama/qwen3.5:397b"
    assert config.agent.temperature == 0.7
    assert config.cron.enabled is True
    assert config.heartbeat.enabled is False
    assert len(config.tools.exec_deny_patterns) > 0


def test_config_roundtrip(tmp_path: Path):
    """Config should survive save/load roundtrip."""
    config_path = tmp_path / "config.json"

    original = NanobotConfig(
        agent={"model": "openai/gpt-5-mini", "temperature": 0.5},
        tools={"brave_api_key": "test-key"},
    )
    save_config(original, config_path)

    loaded = load_config(config_path)
    assert loaded.agent.model == "openai/gpt-5-mini"
    assert loaded.agent.temperature == 0.5
    assert loaded.tools.brave_api_key == "test-key"


def test_load_creates_default(tmp_path: Path):
    """load_config should create a default config file if none exists."""
    config_path = tmp_path / "subdir" / "config.json"
    assert not config_path.exists()

    config = load_config(config_path)
    assert config_path.exists()
    assert config.agent.model == "ollama/qwen3.5:397b"

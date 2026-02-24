"""Pydantic configuration schema for Nanobot.

Config lives at ~/.nanobot/config.json and is auto-created with defaults.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

DEFAULT_CONFIG_DIR = Path.home() / ".nanobot"
DEFAULT_CONFIG_PATH = DEFAULT_CONFIG_DIR / "config.json"


class AgentConfig(BaseModel):
    """Core agent settings."""

    model: str = "ollama/qwen3.5:397b"
    api_base: str | None = None
    workspace: str = str(Path.home() / ".nanobot" / "workspace")
    max_tokens: int = 16384
    temperature: float = 0.7
    memory_window: int = 50


class ProviderConfig(BaseModel):
    """API key overrides (usually set via env vars instead)."""

    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    google_api_key: str | None = None
    ollama_api_key: str | None = None
    groq_api_key: str | None = None


class MCPServerConfig(BaseModel):
    """Single MCP server configuration."""

    command: str = ""
    args: list[str] = Field(default_factory=list)
    env: dict[str, str] = Field(default_factory=dict)
    url: str = ""
    headers: dict[str, str] = Field(default_factory=dict)
    tool_timeout: int = 30


class ToolsConfig(BaseModel):
    """Tool-related settings."""

    brave_api_key: str | None = None
    exec_deny_patterns: list[str] = Field(
        default_factory=lambda: [
            r"rm\s+-rf\s+/",
            r"mkfs\.",
            r"dd\s+if=",
            r":\(\)\{.*\|.*&\s*\}",  # fork bomb
            r">\s*/dev/sd",
            r"chmod\s+-R\s+777\s+/",
            r"curl.*\|\s*sh",
            r"wget.*\|\s*sh",
        ]
    )
    restrict_to_workspace: bool = True
    mcp_servers: dict[str, MCPServerConfig] = Field(default_factory=dict)


class CronConfig(BaseModel):
    """Cron scheduler settings."""

    enabled: bool = True
    jobs_path: str = str(Path.home() / ".nanobot" / "cron" / "jobs.json")
    check_interval_seconds: int = 60


class HeartbeatConfig(BaseModel):
    """Heartbeat service settings."""

    enabled: bool = False
    interval_minutes: int = 30


class TelegramConfig(BaseModel):
    """Telegram bot settings."""

    enabled: bool = False
    token: str = ""
    allow_from: list[str] = Field(default_factory=list)
    proxy: str | None = None
    reply_to_message: bool = False


class NanobotConfig(BaseModel):
    """Top-level configuration for Nanobot."""

    agent: AgentConfig = Field(default_factory=AgentConfig)
    provider: ProviderConfig = Field(default_factory=ProviderConfig)
    tools: ToolsConfig = Field(default_factory=ToolsConfig)
    cron: CronConfig = Field(default_factory=CronConfig)
    heartbeat: HeartbeatConfig = Field(default_factory=HeartbeatConfig)
    telegram: TelegramConfig = Field(default_factory=TelegramConfig)


def _apply_env_overrides(config: NanobotConfig) -> NanobotConfig:
    """Apply environment variable overrides for API keys.

    Env vars fill in config values that are None, without overwriting
    explicitly set config values.
    """
    env_mappings = {
        "BRAVE_API_KEY": ("tools", "brave_api_key"),
        "OPENAI_API_KEY": ("provider", "openai_api_key"),
        "ANTHROPIC_API_KEY": ("provider", "anthropic_api_key"),
        "GOOGLE_API_KEY": ("provider", "google_api_key"),
        "OLLAMA_API_KEY": ("provider", "ollama_api_key"),
        "GROQ_API_KEY": ("provider", "groq_api_key"),
    }

    for env_var, (section, field) in env_mappings.items():
        env_val = os.environ.get(env_var)
        if env_val:
            sub_config = getattr(config, section)
            if getattr(sub_config, field) is None:
                setattr(sub_config, field, env_val)

    # Special handling for non-None defaults
    telegram_token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if telegram_token and not config.telegram.token:
        config.telegram.token = telegram_token

    return config


def load_config(path: Path | None = None) -> NanobotConfig:
    """Load config from disk, creating defaults if not found.

    Environment variables (BRAVE_API_KEY, OPENAI_API_KEY, etc.) fill in
    any config values that are not explicitly set in the JSON file.
    """
    config_path = path or DEFAULT_CONFIG_PATH

    if config_path.exists():
        data: dict[str, Any] = json.loads(config_path.read_text())
        config = NanobotConfig.model_validate(data)
    else:
        # Create default config
        config = NanobotConfig()
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.write_text(config.model_dump_json(indent=2))
        logger.info("Created default config at %s", config_path)

    return _apply_env_overrides(config)


def save_config(config: NanobotConfig, path: Path | None = None) -> None:
    """Save config to disk."""
    config_path = path or DEFAULT_CONFIG_PATH
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(config.model_dump_json(indent=2))

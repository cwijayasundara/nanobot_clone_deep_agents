"""LiteLLM model factory for multi-provider support."""

from __future__ import annotations

import logging
import os

from langchain_core.language_models import BaseChatModel
from langchain_litellm import ChatLiteLLM

from nanobot.config.schema import NanobotConfig

logger = logging.getLogger(__name__)

OLLAMA_CLOUD_BASE_URL = "https://ollama.com/v1"


def create_model(config: NanobotConfig) -> BaseChatModel:
    """Create a ChatLiteLLM model from config.

    LiteLLM routes to the correct provider based on the model string prefix
    (e.g., "openai/gpt-5-mini", "gemini/gemini-3-flash",
    "groq/llama-4-scout-17b-16e-instruct", "ollama/qwen3.5:397b").

    For Ollama Cloud, the native Ollama API (/api/generate) does not support
    bearer-token auth.  When OLLAMA_API_KEY is present we route through the
    OpenAI-compatible endpoint at https://ollama.com/v1 instead.
    """
    # Set API key env vars if provided in config (LiteLLM reads them)
    if config.provider.ollama_api_key:
        os.environ["OLLAMA_API_KEY"] = config.provider.ollama_api_key
    if config.provider.groq_api_key:
        os.environ["GROQ_API_KEY"] = config.provider.groq_api_key

    model = config.agent.model
    ollama_key = config.provider.ollama_api_key or os.environ.get("OLLAMA_API_KEY")

    kwargs: dict = {
        "model": model,
        "max_tokens": config.agent.max_tokens,
        "temperature": config.agent.temperature,
    }

    # Ollama Cloud: route through the OpenAI-compatible endpoint.
    # The native Ollama API (/api/generate) strips auth, causing 401.
    # The /v1 endpoint works like any OpenAI-compatible API.
    if model.startswith("ollama/") and ollama_key:
        bare_model = model.removeprefix("ollama/")
        kwargs["model"] = f"openai/{bare_model}"
        kwargs["api_base"] = config.agent.api_base or OLLAMA_CLOUD_BASE_URL
        kwargs["api_key"] = ollama_key
        logger.info(
            "Ollama cloud detected → using OpenAI-compat endpoint %s, model=%s",
            kwargs["api_base"], bare_model,
        )
    elif config.agent.api_base:
        kwargs["api_base"] = config.agent.api_base

    return ChatLiteLLM(**kwargs)

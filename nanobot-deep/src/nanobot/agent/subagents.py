"""Subagent definitions for Nanobot."""

from __future__ import annotations

from deepagents.middleware.subagents import SubAgent

RESEARCHER_SUBAGENT: SubAgent = {
    "name": "researcher",
    "description": (
        "A research-focused agent for multi-step web research tasks. "
        "Use this when you need to search the web for information, compare "
        "multiple sources, or compile research on a topic. Has access to "
        "brave_search and all file tools."
    ),
    "system_prompt": (
        "You are a research assistant. Your job is to thoroughly research "
        "topics using web search and compile clear, well-sourced summaries. "
        "Always cite your sources with URLs. Search multiple times to get "
        "comprehensive results. Write your findings to files when asked."
    ),
}


def get_default_subagents() -> list[SubAgent]:
    """Return the default subagent configurations.

    The general-purpose subagent is automatically added by create_deep_agent().
    """
    return [RESEARCHER_SUBAGENT]

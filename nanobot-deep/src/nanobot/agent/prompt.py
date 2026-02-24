"""System prompt builder from persona files."""

from __future__ import annotations

from pathlib import Path


PERSONA_FILES = ["AGENTS.md", "SOUL.md", "USER.md", "TOOLS.md"]


def build_system_prompt(workspace: str | Path) -> str:
    """Build system prompt by reading persona files from workspace.

    Each file is wrapped in XML tags: <agents>, <soul>, <user>, <tools>.
    Missing files are silently skipped.
    """
    workspace_path = Path(workspace)
    sections: list[str] = []

    for filename in PERSONA_FILES:
        filepath = workspace_path / filename
        if filepath.exists():
            tag = filename.removesuffix(".md").lower()
            content = filepath.read_text().strip()
            sections.append(f"<{tag}>\n{content}\n</{tag}>")

    if not sections:
        return "You are Nanobot, a helpful personal AI assistant."

    return "\n\n".join(sections)

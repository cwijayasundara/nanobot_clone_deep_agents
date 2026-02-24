"""Tests for skills system setup."""

from __future__ import annotations

from pathlib import Path

import pytest

import yaml


SKILLS_DIR = Path(__file__).resolve().parent.parent / "workspace" / "skills"
MEMORY_DIR = Path(__file__).resolve().parent.parent / "workspace" / "memory"


def _parse_frontmatter(path: Path) -> dict:
    """Parse YAML frontmatter from a SKILL.md file."""
    content = path.read_text()
    if not content.startswith("---"):
        pytest.fail(f"{path} does not start with YAML frontmatter")
    parts = content.split("---", 2)
    if len(parts) < 3:
        pytest.fail(f"{path} has malformed frontmatter")
    return yaml.safe_load(parts[1])


class TestSkillFiles:
    """Test that all skill SKILL.md files exist and have valid frontmatter."""

    @pytest.mark.parametrize("skill_name", ["memory", "cron", "weather", "summarize"])
    def test_skill_file_exists(self, skill_name: str):
        """Each skill directory should have a SKILL.md file."""
        skill_file = SKILLS_DIR / skill_name / "SKILL.md"
        assert skill_file.exists(), f"Missing {skill_file}"

    @pytest.mark.parametrize("skill_name", ["memory", "cron", "weather", "summarize"])
    def test_skill_frontmatter_has_required_fields(self, skill_name: str):
        """SKILL.md frontmatter must have name, description, always."""
        skill_file = SKILLS_DIR / skill_name / "SKILL.md"
        fm = _parse_frontmatter(skill_file)
        assert "name" in fm, f"{skill_name}/SKILL.md missing 'name'"
        assert "description" in fm, f"{skill_name}/SKILL.md missing 'description'"
        assert "always" in fm, f"{skill_name}/SKILL.md missing 'always'"

    def test_memory_skill_always_true(self):
        """Memory skill should have always=true."""
        fm = _parse_frontmatter(SKILLS_DIR / "memory" / "SKILL.md")
        assert fm["always"] is True

    @pytest.mark.parametrize("skill_name", ["cron", "weather", "summarize"])
    def test_non_memory_skills_not_always(self, skill_name: str):
        """Non-memory skills should have always=false."""
        fm = _parse_frontmatter(SKILLS_DIR / skill_name / "SKILL.md")
        assert fm["always"] is False

    @pytest.mark.parametrize("skill_name", ["memory", "cron", "weather", "summarize"])
    def test_skill_has_markdown_body(self, skill_name: str):
        """SKILL.md should have content after frontmatter."""
        skill_file = SKILLS_DIR / skill_name / "SKILL.md"
        content = skill_file.read_text()
        parts = content.split("---", 2)
        body = parts[2].strip()
        assert len(body) > 50, f"{skill_name}/SKILL.md has too short a body"


class TestMemoryTemplates:
    """Test that memory template files exist."""

    def test_memory_md_exists(self):
        """MEMORY.md template should exist."""
        assert (MEMORY_DIR / "MEMORY.md").exists()

    def test_history_md_exists(self):
        """HISTORY.md template should exist."""
        assert (MEMORY_DIR / "HISTORY.md").exists()

"""
Tests for prompt template files in socialosintagent/prompts/.

Verifies:
- Prompt files exist on disk and are loadable via _load_prompt().
- Each template contains only its expected placeholder(s).
- Python str.format() succeeds with the correct kwargs.
- Security boundary instructions are present in both templates.
"""

import re
from pathlib import Path

import pytest

from socialosintagent.llm import _load_prompt

# Path to the prompts directory (mirrors _CURRENT_DIR in llm.py)
PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"


# ── File existence ──────────────────────────────────────────────────

class TestPromptFilesExist:
    def test_prompts_directory_exists(self):
        assert PROMPTS_DIR.is_dir(), f"prompts directory not found at {PROMPTS_DIR}"

    def test_system_analysis_prompt_exists(self):
        path = PROMPTS_DIR / "system_analysis.prompt"
        assert path.is_file(), f"system_analysis.prompt not found at {path}"

    def test_image_analysis_prompt_exists(self):
        path = PROMPTS_DIR / "image_analysis.prompt"
        assert path.is_file(), f"image_analysis.prompt not found at {path}"


# ── Loading via _load_prompt ────────────────────────────────────────

class TestLoadPrompt:
    def test_load_system_analysis_prompt(self):
        content = _load_prompt("system_analysis.prompt")
        assert isinstance(content, str)
        assert len(content) > 100, "system_analysis.prompt seems too short"

    def test_load_image_analysis_prompt(self):
        content = _load_prompt("image_analysis.prompt")
        assert isinstance(content, str)
        assert len(content) > 100, "image_analysis.prompt seems too short"

    def test_load_nonexistent_prompt_raises(self):
        with pytest.raises(FileNotFoundError):
            _load_prompt("does_not_exist.prompt")


# ── Placeholder validation ──────────────────────────────────────────

def _extract_placeholders(template: str) -> set[str]:
    """Extract {placeholder} names from a template, ignoring escaped {{ }}."""
    # Remove escaped braces first
    cleaned = template.replace("{{", "").replace("}}", "")
    return set(re.findall(r"\{(\w+)\}", cleaned))


class TestPlaceholders:
    def test_system_analysis_has_only_current_timestamp(self):
        content = _load_prompt("system_analysis.prompt")
        placeholders = _extract_placeholders(content)
        assert placeholders == {"current_timestamp"}, (
            f"Expected only {{current_timestamp}}, found {placeholders}"
        )

    def test_image_analysis_has_only_context(self):
        content = _load_prompt("image_analysis.prompt")
        placeholders = _extract_placeholders(content)
        assert placeholders == {"context"}, (
            f"Expected only {{context}}, found {placeholders}"
        )


# ── .format() success ───────────────────────────────────────────────

class TestFormatSuccess:
    def test_system_analysis_format(self):
        template = _load_prompt("system_analysis.prompt")
        result = template.format(current_timestamp="2026-02-23 12:00:00 UTC")
        assert "2026-02-23 12:00:00 UTC" in result
        # No remaining unresolved placeholders
        remaining = _extract_placeholders(result)
        assert remaining == set(), f"Unresolved placeholders after format: {remaining}"

    def test_image_analysis_format(self):
        template = _load_prompt("image_analysis.prompt")
        result = template.format(
            context="<image_context>test context</image_context>"
        )
        assert "test context" in result
        remaining = _extract_placeholders(result)
        assert remaining == set(), f"Unresolved placeholders after format: {remaining}"


# ── Security boundary text ──────────────────────────────────────────

class TestSecurityBoundaries:
    def test_system_analysis_contains_untrusted_warning(self):
        content = _load_prompt("system_analysis.prompt")
        content_lower = content.lower()
        assert "untrusted" in content_lower, (
            "system_analysis.prompt should mention UNTRUSTED data handling"
        )

    def test_image_analysis_contains_untrusted_warning(self):
        content = _load_prompt("image_analysis.prompt")
        content_lower = content.lower()
        assert "untrusted" in content_lower, (
            "image_analysis.prompt should mention UNTRUSTED data handling"
        )

    def test_system_analysis_references_xml_tags(self):
        """The system prompt should reference the XML tags used in user messages."""
        content = _load_prompt("system_analysis.prompt")
        for tag in ["user_query", "text_evidence", "vision_evidence"]:
            assert tag in content, (
                f"system_analysis.prompt should reference <{tag}> XML tag"
            )

    def test_system_analysis_mentions_injection(self):
        content = _load_prompt("system_analysis.prompt")
        content_lower = content.lower()
        assert "injection" in content_lower, (
            "system_analysis.prompt should warn about prompt injection"
        )

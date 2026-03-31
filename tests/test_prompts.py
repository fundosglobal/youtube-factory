"""
Unit tests for YouTube Factory prompts and JSON parsing.
"""

import json
import pytest
import prompts


class TestPrompts:
    """Test prompt generation functions."""

    def test_research_prompt_format(self):
        """Test that research prompt includes required object."""
        object_name = "test_object"
        prompt = prompts.RESEARCH_PROMPT.format(object=object_name)
        assert object_name in prompt
        assert "raw_materials" in prompt
        assert "manufacturing_steps" in prompt

    def test_script_prompt_format(self):
        """Test script prompt formatting."""
        prompt = prompts.SCRIPT_PROMPT.format(
            channel_name="Test Channel",
            object="test_object",
            research_data='{"test": "data"}',
            video_length=5
        )
        assert "Test Channel" in prompt
        assert "test_object" in prompt
        assert "5 minutes" in prompt

    def test_video_prompts_format(self):
        """Test video prompts formatting."""
        prompt = prompts.VIDEO_PROMPTS_PROMPT.format(
            sections_data='[{"test": "data"}]',
            style="test_style"
        )
        assert "test_style" in prompt
        assert '[{"test": "data"}]' in prompt

    def test_thumbnail_prompt_format(self):
        """Test thumbnail prompt formatting."""
        prompt = prompts.THUMBNAIL_PROMPT.format(
            title="Test Title",
            object="test_object"
        )
        assert "Test Title" in prompt
        assert "test_object" in prompt

    def test_seo_prompt_format(self):
        """Test SEO prompt formatting."""
        prompt = prompts.SEO_PROMPT.format(
            object="test_object",
            channel_name="Test Channel",
            title="Test Title"
        )
        assert "test_object" in prompt
        assert "Test Channel" in prompt
        assert "Test Title" in prompt


class TestJSONParsing:
    """Test JSON parsing edge cases."""

    def test_valid_json_parsing(self):
        """Test parsing valid JSON."""
        test_json = '{"key": "value", "number": 42}'
        parsed = json.loads(test_json)
        assert parsed["key"] == "value"
        assert parsed["number"] == 42

    def test_malformed_json_with_markdown(self):
        """Test extracting JSON from markdown-wrapped responses."""
        # Simulate LLM response with markdown
        response = "```json\n{\"key\": \"value\"}\n```"
        # Extract JSON part
        start_idx = response.find("{")
        end_idx = response.rfind("}") + 1
        if start_idx != -1 and end_idx > start_idx:
            extracted = response[start_idx:end_idx]
            parsed = json.loads(extracted)
            assert parsed["key"] == "value"

    def test_json_with_extra_text(self):
        """Test extracting JSON from response with extra text."""
        response = "Here is the JSON: {\"key\": \"value\"} and some more text."
        start_idx = response.find("{")
        end_idx = response.rfind("}") + 1
        if start_idx != -1 and end_idx > start_idx:
            extracted = response[start_idx:end_idx]
            parsed = json.loads(extracted)
            assert parsed["key"] == "value"

    def test_invalid_json_raises_error(self):
        """Test that invalid JSON raises appropriate error."""
        invalid_json = "{invalid json"
        with pytest.raises(json.JSONDecodeError):
            json.loads(invalid_json)
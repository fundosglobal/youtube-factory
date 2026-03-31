"""
Unit tests for YouTube Factory configuration validation.
"""

import os
import shutil
import pytest
import config


class TestConfigValidation:
    """Test configuration validation functions."""

    def test_validate_config_with_valid_keys(self, monkeypatch):
        """Test validation passes with valid API keys."""
        # Mock environment variables
        monkeypatch.setenv("OPENAI_API_KEY", "test_key")
        monkeypatch.setenv("ELEVENLABS_API_KEY", "test_key")
        monkeypatch.setenv("REPLICATE_API_TOKEN", "test_token")

        # Mock shutil.which to return ffmpeg path
        monkeypatch.setattr(shutil, "which", lambda x: "/usr/bin/ffmpeg" if x == "ffmpeg" else None)

        # Reload config to pick up new env vars
        import importlib
        importlib.reload(config)

        # Should not raise exception
        result = config.validate_config()
        assert result is True

    def test_validate_config_missing_openai_key(self, monkeypatch, capsys):
        """Test validation fails with missing OpenAI key."""
        monkeypatch.setenv("OPENAI_API_KEY", "YOUR_API_KEY_HERE")
        monkeypatch.setenv("ELEVENLABS_API_KEY", "test_key")
        monkeypatch.setenv("REPLICATE_API_TOKEN", "test_token")
        monkeypatch.setattr(shutil, "which", lambda x: "/usr/bin/ffmpeg")

        import importlib
        importlib.reload(config)

        with pytest.raises(SystemExit):
            config.validate_config()

        captured = capsys.readouterr()
        assert "OpenAI API key not set" in captured.out

    def test_validate_config_missing_ffmpeg(self, monkeypatch, capsys):
        """Test validation fails with missing FFmpeg."""
        monkeypatch.setenv("OPENAI_API_KEY", "test_key")
        monkeypatch.setenv("ELEVENLABS_API_KEY", "test_key")
        monkeypatch.setenv("REPLICATE_API_TOKEN", "test_token")
        monkeypatch.setattr(shutil, "which", lambda x: None)

        import importlib
        importlib.reload(config)

        with pytest.raises(SystemExit):
            config.validate_config()

        captured = capsys.readouterr()
        assert "FFmpeg not found" in captured.out

    def test_validate_config_warnings_for_optional_keys(self, monkeypatch, capsys):
        """Test warnings for missing optional API keys."""
        monkeypatch.setenv("OPENAI_API_KEY", "test_key")
        monkeypatch.setenv("ELEVENLABS_API_KEY", "YOUR_ELEVENLABS_KEY_HERE")
        monkeypatch.setenv("REPLICATE_API_TOKEN", "YOUR_REPLICATE_TOKEN_HERE")
        monkeypatch.setattr(shutil, "which", lambda x: "/usr/bin/ffmpeg")

        import importlib
        importlib.reload(config)

        result = config.validate_config()
        assert result is True

        captured = capsys.readouterr()
        assert "ElevenLabs API key not set" in captured.out
        assert "Replicate API token not set" in captured.out
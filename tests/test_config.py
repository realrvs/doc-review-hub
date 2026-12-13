"""Tests for config module."""

import pytest
from pathlib import Path
from doc_review_hub.config import load_config, get_config_dir, DEFAULT_CONFIG


class TestLoadConfig:
    """Test configuration loading."""

    def test_default_config(self):
        """Test that default config returns expected values."""
        config = load_config()
        assert config == DEFAULT_CONFIG
        assert config["markdown_file"] == "text.md"
        assert config["docx_output"] == "text.docx"

    def test_config_with_custom_path(self, tmp_path):
        """Test loading config from custom path."""
        config_file = tmp_path / "custom.yaml"
        config_file.write_text(
            "markdown_file: custom.md\n",
            encoding="utf-8",
        )

        config = load_config(str(config_file))
        assert config["markdown_file"] == "custom.md"
        assert config["docx_output"] == DEFAULT_CONFIG["docx_output"]

    def test_config_merges_with_defaults(self, tmp_path):
        """Test that custom config merges with defaults."""
        config_file = tmp_path / "partial.yaml"
        config_file.write_text(
            "markdown_file: test.md\n",
            encoding="utf-8",
        )

        config = load_config(str(config_file))
        assert config["markdown_file"] == "test.md"
        assert config["docx_output"] == DEFAULT_CONFIG["docx_output"]
        assert config["fonts"] == DEFAULT_CONFIG["fonts"]

    def test_config_with_fonts(self, tmp_path):
        """Test loading config with font settings."""
        config_file = tmp_path / "fonts.yaml"
        config_file.write_text(
            "fonts:\n  main: Times New Roman\n  mono: Courier New\n  size: 14\n",
            encoding="utf-8",
        )

        config = load_config(str(config_file))
        assert config["fonts"]["main"] == "Times New Roman"
        assert config["fonts"]["mono"] == "Courier New"
        assert config["fonts"]["size"] == 14

    def test_config_with_margins(self, tmp_path):
        """Test loading config with margin settings."""
        config_file = tmp_path / "margins.yaml"
        config_file.write_text(
            "margins:\n  top: 30\n  bottom: 30\n  left: 25\n  right: 25\n",
            encoding="utf-8",
        )

        config = load_config(str(config_file))
        assert config["margins"]["top"] == 30
        assert config["margins"]["bottom"] == 30

    def test_nonexistent_config_returns_defaults(self):
        """Test that non-existent config returns defaults."""
        config = load_config("nonexistent.yaml")
        assert config == DEFAULT_CONFIG

    def test_empty_config_returns_defaults(self, tmp_path):
        """Test that empty config file returns defaults."""
        config_file = tmp_path / "empty.yaml"
        config_file.write_text("", encoding="utf-8")

        config = load_config(str(config_file))
        assert config == DEFAULT_CONFIG

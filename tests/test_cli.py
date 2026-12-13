"""Tests for CLI module."""

import pytest
from click.testing import CliRunner
from doc_review_hub.cli import main


class TestCLI:
    """Test CLI commands."""

    def test_help(self):
        """Test help command."""
        runner = CliRunner()
        result = runner.invoke(main, ["--help"])
        assert result.exit_code == 0
        assert "docx" in result.output
        assert "extract" in result.output

    def test_docx_help(self):
        """Test docx subcommand help."""
        runner = CliRunner()
        result = runner.invoke(main, ["docx", "--help"])
        assert result.exit_code == 0
        assert "--input" in result.output

    def test_extract_help(self):
        """Test extract subcommand help."""
        runner = CliRunner()
        result = runner.invoke(main, ["extract", "--help"])
        assert result.exit_code == 0
        assert "--output" in result.output

    def test_extract_no_files(self):
        """Test extract with no files provided."""
        runner = CliRunner()
        result = runner.invoke(main, ["extract"])
        # extract requires at least one file argument
        assert result.exit_code != 0

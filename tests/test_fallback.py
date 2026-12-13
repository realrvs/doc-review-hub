"""Tests for graceful fallback and anchor rebinding."""

import pytest
import json
from pathlib import Path
from doc_review_hub.commands.extract import run, rebind_comments_to_md


class TestGracefulFallback:
    """Test graceful handling of edge cases."""

    def test_empty_files_list(self, tmp_path):
        """Test empty files list creates empty output."""
        output = tmp_path / "empty.json"
        run([], str(output))
        assert output.exists()
        with open(output) as f:
            data = json.load(f)
        assert data == []

    def test_nonexistent_file_skipped(self, tmp_path):
        """Test nonexistent file is skipped with warning."""
        output = tmp_path / "result.json"
        run(["nonexistent.docx"], str(output))
        assert output.exists()
        with open(output) as f:
            data = json.load(f)
        assert data == []

    def test_empty_docx_no_comments(self, tmp_path):
        """Test DOCX without comments returns empty list."""
        from docx import Document
        docx_file = tmp_path / "empty.docx"
        doc = Document()
        doc.add_paragraph("Test text")
        doc.save(str(docx_file))

        output = tmp_path / "result.json"
        run([str(docx_file)], str(output))
        assert output.exists()
        with open(output) as f:
            data = json.load(f)
        assert data == []


class TestAnchorRebinding:
    """Test anchor-based comment rebinding to Markdown."""

    def test_rebind_to_existing_anchor(self, tmp_path):
        """Test rebinding comment to existing anchor text."""
        md_file = tmp_path / "test.md"
        md_file.write_text(
            "# Title\n\nSome text\nAnother line\n",
            encoding="utf-8",
        )

        comments = [
            {"anchor": "Some text", "text": "Comment 1"},
            {"anchor": "Nonexistent", "text": "Comment 2"},
        ]

        result = rebind_comments_to_md(comments, str(md_file))

        assert result[0]["line_number"] == 3
        assert result[0]["rebound"] is True
        assert result[1]["line_number"] is None
        assert result[1]["rebound"] is False

    def test_rebind_to_headers_skipped(self, tmp_path):
        """Test that headers are not used as anchors."""
        md_file = tmp_path / "test.md"
        md_file.write_text(
            "# Title\n\n## Chapter 1\n\nSome text\n",
            encoding="utf-8",
        )

        comments = [{"anchor": "Chapter 1", "text": "Comment"}]
        result = rebind_comments_to_md(comments, str(md_file))

        assert result[0]["line_number"] is None
        assert result[0]["rebound"] is False

    def test_rebind_to_images_skipped(self, tmp_path):
        """Test that image lines are not used as anchors."""
        md_file = tmp_path / "test.md"
        md_file.write_text(
            "# Title\n\n![Logo](image.png)\nSome text\n",
            encoding="utf-8",
        )

        comments = [{"anchor": "![Logo](image.png)", "text": "Comment"}]
        result = rebind_comments_to_md(comments, str(md_file))

        assert result[0]["line_number"] is None
        assert result[0]["rebound"] is False

    def test_rebind_no_md_path(self):
        """Test rebinding with no Markdown path."""
        comments = [{"anchor": "Some text", "text": "Comment"}]
        result = rebind_comments_to_md(comments, None)
        assert result[0]["line_number"] is None
        assert result[0]["rebound"] is False

    def test_rebind_nonexistent_md_path(self, tmp_path):
        """Test rebinding with nonexistent Markdown path."""
        comments = [{"anchor": "Some text", "text": "Comment"}]
        result = rebind_comments_to_md(comments, "nonexistent.md")
        assert result[0]["line_number"] is None
        assert result[0]["rebound"] is False

    def test_rebind_preserves_other_fields(self, tmp_path):
        """Test that rebinding preserves all comment fields."""
        md_file = tmp_path / "test.md"
        md_file.write_text("Some text\n", encoding="utf-8")

        comments = [
            {
                "anchor": "Some text",
                "text": "Comment",
                "author": "Test Author",
                "source": "test.docx",
                "format": "docx",
            }
        ]

        result = rebind_comments_to_md(comments, str(md_file))

        assert result[0]["author"] == "Test Author"
        assert result[0]["source"] == "test.docx"
        assert result[0]["format"] == "docx"
        assert result[0]["line_number"] == 1
        assert result[0]["rebound"] is True

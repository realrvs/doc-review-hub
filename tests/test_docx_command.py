"""Tests for doc_review_hub.commands.docx module."""

import pytest
from pathlib import Path
from docx import Document


class TestDocxGeneration:
    """Test DOCX generation from Markdown."""

    def test_generate_docx_basic(self, tmp_path):
        """Test basic DOCX generation."""
        from doc_review_hub.commands.docx import generate

        md_file = tmp_path / "test.md"
        md_file.write_text("# Test\n\nSome text.", encoding="utf-8")

        output = tmp_path / "output.docx"
        generate(str(md_file), str(output))

        assert output.exists()
        doc = Document(str(output))
        assert len(doc.paragraphs) > 0

    def test_generate_docx_with_image(self, tmp_path):
        """Test DOCX generation with image reference."""
        from doc_review_hub.commands.docx import generate

        md_file = tmp_path / "test.md"
        md_file.write_text("# Test\n\n![Alt](image.png)", encoding="utf-8")

        output = tmp_path / "output.docx"
        generate(str(md_file), str(output))

        assert output.exists()

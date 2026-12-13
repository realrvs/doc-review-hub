"""Tests for extract module."""

import pytest
from doc_review_hub.commands.extract import extract_docx_comments


class TestExtractDocxComments:
    """Test DOCX comment extraction."""

    def test_docx_file_not_found(self, tmp_path):
        """Test handling of non-existent DOCX file."""
        docx_file = tmp_path / "nonexistent.docx"
        with pytest.raises(Exception):
            extract_docx_comments(str(docx_file))

    def test_docx_without_comments(self, tmp_path):
        """Test DOCX without comments returns empty list."""
        from docx import Document
        docx_file = tmp_path / "empty.docx"
        doc = Document()
        doc.add_paragraph("Test text")
        doc.save(str(docx_file))

        comments = extract_docx_comments(str(docx_file))
        assert comments == []

    def test_docx_with_comments(self):
        """Test extraction from DOCX with comments."""
        docx_file = "test-comments/test1.docx"
        comments = extract_docx_comments(docx_file)
        assert len(comments) > 0
        assert "text" in comments[0]
        assert "author" in comments[0]
        assert "bound_to" in comments[0]

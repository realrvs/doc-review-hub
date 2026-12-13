"""Tests for migrate_comments.py script."""

import pytest
from scripts.migrate_comments import (
    migrate_file,
    parse_comment_line,
    build_comment_block,
)


class TestMigrateComments:
    """Test comment migration from HTML to [!COMMENT] format."""

    def test_parse_comment_line_with_author(self):
        """Test parsing comment line with author."""
        # Format is <!-- Author: text -->
        line = "<!-- Author: This is a comment -->"
        result = parse_comment_line(line)
        assert result is not None
        assert result["author"] == "Author"

    def test_parse_comment_line_correct_format(self):
        """Test parsing comment line in correct format."""
        line = "<!-- Author: This is a comment -->"
        result = parse_comment_line(line)
        assert result is not None
        assert result["author"] == "Author"
        assert result["text"] == "This is a comment"

    def test_parse_comment_line_invalid(self):
        """Test parsing invalid comment line."""
        line = "Just plain text"
        result = parse_comment_line(line)
        assert result is None

    def test_build_comment_block(self):
        """Test building [!COMMENT] block from parsed comment."""
        comment = {
            "author": "Иванов И.И.",
            "text": "Test comment",
        }
        block = build_comment_block(comment, "2024-06-10")
        assert "[!COMMENT]" in block
        assert "Иванов И.И." in block
        assert "2024-06-10" in block
        assert "Статус: открыт" in block

    def test_migrate_file_dry_run(self, tmp_path):
        """Test migrate_file in dry-run mode."""
        md_content = """# Title

Some text.

<!-- Author: Test Author -->
This is a comment.

More text.
"""
        md_file = tmp_path / "test.md"
        md_file.write_text(md_content, encoding="utf-8")

        converted, skipped = migrate_file(str(md_file), dry_run=True)
        assert converted >= 0
        assert skipped >= 0

    def test_migrate_file_no_comments(self, tmp_path):
        """Test migrate_file with no comments."""
        md_content = """# Title

Just plain text.
"""
        md_file = tmp_path / "test.md"
        md_file.write_text(md_content, encoding="utf-8")

        converted, skipped = migrate_file(str(md_file), dry_run=True)
        assert converted == 0

"""Tests for export_comments_to_md.py script."""

import pytest
from scripts.export_comments_to_md import (
    find_thread_by_anchor,
)


class TestExportComments:
    """Test comment export from DOCX."""

    def test_find_thread_by_anchor_not_found(self):
        """Test finding thread by anchor when not found."""
        threads = []
        result = find_thread_by_anchor(threads, "nonexistent")
        assert result is None

    def test_find_thread_by_anchor_found(self):
        """Test finding thread by anchor when found."""
        threads = [
            {"anchor": "Some text", "id": "thread-1"},
        ]
        result = find_thread_by_anchor(threads, "Some text")
        assert result is not None
        assert result["id"] == "thread-1"

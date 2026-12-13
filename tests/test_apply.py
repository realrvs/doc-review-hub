"""Tests for apply_comments.py script."""

import pytest
from scripts.apply_comments import (
    compute_anchor_hash,
    extract_initials,
)


class TestApplyComments:
    """Test comment application helpers."""

    def test_compute_anchor_hash(self):
        """Test anchor hash computation."""
        anchor = "Some text to hash"
        hash1 = compute_anchor_hash(anchor)
        hash2 = compute_anchor_hash(anchor)
        assert hash1 == hash2
        assert hash1.startswith("sha256:")
        assert len(hash1) == 23  # "sha256:" + 16 hex chars

    def test_extract_initials_two_parts(self):
        """Test initials extraction from two-part name."""
        # extract_initials takes parts[1:] (after first name)
        # "Иванов И.И." -> parts = ["Иванов", "И.И."] -> parts[1:] = ["И.И."]
        # initials = ''.join(p[0] for p in parts[1:] if p[0].isalpha())[:2]
        # p[0] for "И.И." is "И" which is alpha -> initials = "И"
        assert extract_initials("Иванов И.И.") == "И"

    def test_extract_initials_english(self):
        """Test initials extraction from English name."""
        assert extract_initials("John Doe") == "D"

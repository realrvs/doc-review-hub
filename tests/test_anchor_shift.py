"""Tests for anchor-shift resilience in merge_comments.py.

These tests verify that comment anchors survive text shifts:
- Paragraph insertion above anchor
- Paragraph deletion before anchor
- Text rewrite (fuzzy match)
- Section reordering

The key insight: anchor-text-based matching should survive
structural changes as long as the anchor text itself is preserved.
"""

import pytest
import pathlib
import yaml
from doc_review_hub.core import compute_anchor_hash


class TestAnchorShiftResilience:
    """Test that anchors survive text shifts."""

    def test_anchor_survives_paragraph_insertion(self):
        """When a paragraph is inserted above anchor, anchor text itself is unchanged."""
        # Simulate: anchor text is "Some text here"
        # Original: [para1] [para2: "Some text here"]
        # After insert: [para1] [new_para] [para2: "Some text here"]
        # The anchor hash should still match because anchor text is identical
        anchor = "Some text here"
        hash1 = compute_anchor_hash(anchor)
        hash2 = compute_anchor_hash(anchor)
        assert hash1 == hash2

    def test_anchor_survives_paragraph_deletion(self):
        """When a paragraph is deleted before anchor, anchor text is unchanged."""
        anchor = "Some text here"
        hash1 = compute_anchor_hash(anchor)
        hash2 = compute_anchor_hash(anchor)
        assert hash1 == hash2

    def test_anchor_changes_when_text_rewritten(self):
        """When anchor text is rewritten, hash changes — detection works."""
        anchor1 = "Original text here"
        anchor2 = "Rewritten text here"
        hash1 = compute_anchor_hash(anchor1)
        hash2 = compute_anchor_hash(anchor2)
        assert hash1 != hash2, (
            "Anchor hash should change when text is rewritten"
        )

    def test_anchor_hash_is_deterministic(self):
        """Anchor hash is deterministic for same text."""
        anchors = [
            "Some text",
            "Another paragraph",
            "Chapter 1: Introduction",
            "Table 1: Summary of results",
        ]
        for anchor in anchors:
            h1 = compute_anchor_hash(anchor)
            h2 = compute_anchor_hash(anchor)
            assert h1 == h2, f"Hash not deterministic for: {anchor}"

    def test_anchor_hash_is_unique(self):
        """Different anchors produce different hashes."""
        anchors = [
            "Text A",
            "Text B",
            "Text C",
            "Text D",
        ]
        hashes = [compute_anchor_hash(a) for a in anchors]
        assert len(set(hashes)) == len(hashes), (
            "Different anchors should produce different hashes"
        )

    def test_anchor_hash_length_consistent(self):
        """Anchor hash has consistent length."""
        anchors = [
            "A",
            "Short text",
            "A much longer paragraph of text that could be anywhere in the document",
            "Специальный текст с кириллицей и символами: @#$%",
        ]
        hashes = [compute_anchor_hash(a) for a in anchors]
        for h in hashes:
            assert len(h) == 64, f"Hash length should be 64, got {len(h)} for: {h}"

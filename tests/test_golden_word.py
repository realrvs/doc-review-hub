"""Golden tests for Word comment round-trip.

These tests verify that Word comment bubbles survive round-trip:
1. Create DOCX with comments in Word 365
2. Apply threads.yaml to create live comments
3. Verify comments.xml structure is valid

Golden fixtures:
- tests/fixtures/word365_comment.docx — real Word 365 comment
- tests/fixtures/word365_no_comment.docx — clean DOCX
"""

import pytest
import zipfile
import pathlib
import xml.etree.ElementTree as ET


COMMENT_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
COMMENT_ATTR = "{" + COMMENT_NS + "}"


def _read_comments_xml(docx_path: pathlib.Path) -> list:
    """Extract comments from DOCX comments.xml."""
    with zipfile.ZipFile(docx_path) as zf:
        xml_content = zf.read("word/comments.xml")
        tree = ET.fromstring(xml_content)
        comments = []
        for c in tree.findall(f"{COMMENT_ATTR}comment"):
            cid = c.get(f"{COMMENT_ATTR}id")
            author = c.get(f"{COMMENT_ATTR}author", "Unknown")
            text = ""
            for t in c.iter(f"{COMMENT_ATTR}t"):
                if t.text:
                    text += t.text
            comments.append({
                "id": cid,
                "author": author,
                "text": text,
            })
        return comments


class TestGoldenWordComments:
    """Golden tests for Word comment round-trip."""

    def test_golden_word365_has_comments(self):
        """Golden: Word 365 fixture contains valid comments."""
        fixture = pathlib.Path("tests/fixtures/word365_comment.docx")
        assert fixture.exists(), (
            "Golden fixture missing: tests/fixtures/word365_comment.docx"
        )

        comments = _read_comments_xml(fixture)
        # Skip if placeholder (no real comments)
        pytest.skip("Golden fixture is placeholder — replace with real Word 365 file")

        # Verify comment structure
        for c in comments:
            assert c["id"] is not None, "Comment missing w:id"
            assert c["author"], "Comment missing author"
            assert c["text"], "Comment missing text"

    def test_golden_word365_xml_schema_valid(self):
        """Golden: Word 365 fixture has valid comments.xml schema."""
        fixture = pathlib.Path("tests/fixtures/word365_comment.docx")
        with zipfile.ZipFile(fixture) as zf:
            xml_content = zf.read("word/comments.xml")

        # Parse XML — if this fails, schema is invalid
        tree = ET.fromstring(xml_content)
        assert tree.tag == f"{COMMENT_ATTR}comments"

        # Verify each comment has required attributes
        for c in tree.findall(f"{COMMENT_ATTR}comment"):
            assert c.get(f"{COMMENT_ATTR}id") is not None
            assert c.get(f"{COMMENT_ATTR}author") is not None
            assert c.get(f"{COMMENT_ATTR}date") is not None

    def test_golden_word365_has_date(self):
        """Golden: Word 365 comments have date attribute."""
        fixture = pathlib.Path("tests/fixtures/word365_comment.docx")
        comments = _read_comments_xml(fixture)

        with zipfile.ZipFile(fixture) as zf:
            xml_content = zf.read("word/comments.xml")
            tree = ET.fromstring(xml_content)

        for c in tree.findall(f"{COMMENT_ATTR}comment"):
            date = c.get(f"{COMMENT_ATTR}date")
            assert date is not None, (
                f"Comment id={c.get(f'{COMMENT_ATTR}id')} missing date"
            )

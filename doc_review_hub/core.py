"""Unified core for doc-review-hub.

Common utilities shared across scripts:
- DOCX comment extraction
- threads.yaml schema management
- Anchor hash computation
- Comment matching (exact + fuzzy)
"""

import hashlib
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Optional


COMMENT_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
COMMENT_ATTR = "{" + COMMENT_NS + "}"

# Schema version for threads.yaml
THREADS_SCHEMA_VERSION = "1.0"


def compute_anchor_hash(anchor: str) -> str:
    """Compute SHA-256 hash of anchor text (first 64 hex chars)."""
    return hashlib.sha256(anchor.encode("utf-8")).hexdigest()


def extract_comments_from_docx(docx_path: str) -> list:
    """Extract comments from DOCX with source_id (w:id) and anchor."""
    with zipfile.ZipFile(docx_path, "r") as zf:
        xml_content = zf.read("word/comments.xml")
        tree = ET.fromstring(xml_content)

        comments = {}
        for c in tree.findall(f"{COMMENT_ATTR}comment"):
            cid = c.get(f"{COMMENT_ATTR}id")
            if cid is None:
                continue

            author = c.get(f"{COMMENT_ATTR}author", "Unknown")
            date = c.get(f"{COMMENT_ATTR}date", "")
            text = ""
            for t in c.iter(f"{COMMENT_ATTR}t"):
                if t.text:
                    text += t.text

            comments[cid] = {
                "source_id": cid,
                "author": author,
                "date": date,
                "text": text,
                "anchor": "",  # Will be filled by caller
            }

        return list(comments.values())


def extract_anchor_from_docx(docx_path: str) -> dict:
    """Extract paragraph text -> index mapping from DOCX.

    Returns dict: {paragraph_text: paragraph_index}
    Used to bind comments to their anchor paragraphs.
    """
    with zipfile.ZipFile(docx_path, "r") as zf:
        xml_content = zf.read("word/document.xml")
        tree = ET.fromstring(xml_content)

        anchor_map = {}
        for i, p in enumerate(tree.findall(f"{COMMENT_ATTR}p")):
            text = ""
            for r in p.findall(f"{COMMENT_ATTR}r"):
                for t in r.findall(f"{COMMENT_ATTR}t"):
                    if t.text:
                        text += t.text
            if text.strip():
                anchor_map[text.strip()] = i

        return anchor_map


def bind_comments_to_anchors(
    comments: list, anchor_map: dict
) -> list:
    """Bind comments to their anchor paragraphs.

    Uses anchor text from comments.xml to find matching paragraphs.
    """
    for comment in comments:
        # Try exact match first
        if comment["text"] in anchor_map:
            comment["anchor"] = comment["text"]
            comment["anchor_index"] = anchor_map[comment["text"]]
            continue

        # Try partial match (first 100 chars)
        partial = comment["text"][:100]
        for anchor_text, idx in anchor_map.items():
            if partial in anchor_text or anchor_text in partial:
                comment["anchor"] = anchor_text
                comment["anchor_index"] = idx
                break

    return comments


def load_threads_yaml(yaml_path: str) -> dict:
    """Load threads.yaml with schema validation."""
    path = Path(yaml_path)
    if not path.exists():
        return {"schema_version": THREADS_SCHEMA_VERSION, "threads": []}

    with open(path, "r", encoding="utf-8") as f:
        data = ET.fromstring("") if False else __import__("yaml").safe_load(f)

    if data is None:
        data = {}

    # Ensure schema_version
    if "schema_version" not in data:
        data["schema_version"] = THREADS_SCHEMA_VERSION

    if "threads" not in data:
        data["threads"] = []

    return data


def save_threads_yaml(data: dict, yaml_path: str) -> None:
    """Save threads.yaml with schema version."""
    data["schema_version"] = THREADS_SCHEMA_VERSION
    path = Path(yaml_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "w", encoding="utf-8") as f:
        __import__("yaml").dump(data, f, allow_unicode=True, default_flow_style=False)


def find_thread_by_anchor(threads: list, anchor: str) -> Optional[dict]:
    """Find a thread by its anchor text."""
    for thread in threads:
        if thread.get("anchor") == anchor:
            return thread
    return None


def find_entry_by_source_id(thread: dict, source_id: str) -> Optional[dict]:
    """Find an entry in a thread by its source_id (w:id)."""
    for entry in thread.get("entries", []):
        if entry.get("source_id") == source_id:
            return entry
    return None

"""Tests for doc_review_hub.core module."""

import pytest
import pathlib
import yaml
from doc_review_hub.core import (
    compute_anchor_hash,
    load_threads_yaml,
    save_threads_yaml,
    find_thread_by_anchor,
    find_entry_by_source_id,
)


class TestAnchorHash:
    """Test anchor hash computation."""

    def test_deterministic(self):
        """Hash is deterministic for same text."""
        assert compute_anchor_hash("text") == compute_anchor_hash("text")

    def test_unique_for_different_text(self):
        """Different texts produce different hashes."""
        h1 = compute_anchor_hash("text1")
        h2 = compute_anchor_hash("text2")
        assert h1 != h2

    def test_length_64(self):
        """Hash is 64 hex chars (SHA-256)."""
        assert len(compute_anchor_hash("any text")) == 64

    def test_unicode(self):
        """Hash works with Unicode text."""
        h1 = compute_anchor_hash("Текст на кириллице")
        h2 = compute_anchor_hash("Текст на кириллице")
        assert h1 == h2
        assert len(h1) == 64


class TestThreadsYaml:
    """Test threads.yaml loading/saving with schema version."""

    def test_load_empty_yaml(self, tmp_path):
        """Load non-existent YAML returns empty structure."""
        result = load_threads_yaml(str(tmp_path / "nonexistent.yaml"))
        assert result["schema_version"] == "1.0"
        assert result["threads"] == []

    def test_load_existing_yaml(self, tmp_path):
        """Load existing YAML preserves data."""
        yaml_file = tmp_path / "threads.yaml"
        yaml_file.write_text("threads: []\n", encoding="utf-8")

        result = load_threads_yaml(str(yaml_file))
        assert result["threads"] == []

    def test_load_yaml_adds_schema_version(self, tmp_path):
        """Load YAML without schema_version adds it."""
        yaml_file = tmp_path / "threads.yaml"
        yaml_file.write_text("threads: []\n", encoding="utf-8")

        result = load_threads_yaml(str(yaml_file))
        assert "schema_version" in result

    def test_save_yaml_creates_schema_version(self, tmp_path):
        """Save YAML includes schema_version."""
        yaml_file = tmp_path / "threads.yaml"
        data = {"threads": []}
        save_threads_yaml(data, str(yaml_file))

        loaded = yaml.safe_load(yaml_file.read_text())
        assert loaded["schema_version"] == "1.0"

    def test_save_yaml_creates_parent_dir(self, tmp_path):
        """Save YAML creates parent directories."""
        yaml_file = tmp_path / "subdir" / "threads.yaml"
        data = {"threads": []}
        save_threads_yaml(data, str(yaml_file))
        assert yaml_file.exists()


class TestThreadSearch:
    """Test thread/entry search functions."""

    def test_find_thread_by_anchor_found(self):
        """Find thread by anchor when it exists."""
        threads = [
            {"anchor": "Some text", "id": "thread-1"},
        ]
        result = find_thread_by_anchor(threads, "Some text")
        assert result is not None
        assert result["id"] == "thread-1"

    def test_find_thread_by_anchor_not_found(self):
        """Find thread by anchor when it doesn't exist."""
        threads = []
        result = find_thread_by_anchor(threads, "nonexistent")
        assert result is None

    def test_find_entry_by_source_id_found(self):
        """Find entry by source_id when it exists."""
        thread = {
            "entries": [
                {"source_id": "w:id-1", "text": "Comment"},
            ]
        }
        result = find_entry_by_source_id(thread, "w:id-1")
        assert result is not None
        assert result["text"] == "Comment"

    def test_find_entry_by_source_id_not_found(self):
        """Find entry by source_id when it doesn't exist."""
        thread = {"entries": []}
        result = find_entry_by_source_id(thread, "nonexistent")
        assert result is None

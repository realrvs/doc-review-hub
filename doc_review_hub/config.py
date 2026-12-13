"""Configuration loader for doc-review-hub."""

import os
from pathlib import Path

import yaml

DEFAULT_CONFIG = {
    "markdown_file": "text.md",
    "docx_output": "text.docx",
    "fonts": {"main": "Arial", "mono": "Consolas", "size": 12},
    "margins": {"top": 25, "bottom": 25, "left": 20, "right": 20},
    "comments_dir": "comments",
    "unified_output": "comments/unified.json",
    "comments_markdown": "text_with_comments.md",
}


def load_config(config_path: str = None) -> dict:
    """Load configuration from YAML file or use defaults."""
    config = DEFAULT_CONFIG.copy()

    if config_path:
        path = Path(config_path)
    else:
        # Try common locations
        for name in ["config.yaml", "config.yml", ".doc-review-hub.yaml"]:
            path = Path(name)
            if path.exists():
                break
        else:
            return config

    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            user_config = yaml.safe_load(f) or {}
            config.update(user_config)

    return config


def get_config_dir() -> Path:
    """Get the directory where config.yaml is located."""
    for name in ["config.yaml", "config.yml"]:
        if Path(name).exists():
            return Path(name).parent
    return Path.cwd()

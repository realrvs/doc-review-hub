"""Generate DOCX from Markdown."""

from docx import Document
import sys
from pathlib import Path


def generate(md_path: str, docx_path: str) -> None:
    """Generate DOCX from Markdown file."""
    md_file = Path(md_path)
    docx_file = Path(docx_path)

    if not md_file.exists():
        print(f"Error: Markdown file '{md_path}' not found")
        sys.exit(1)

    doc = Document()
    doc.add_heading("Document", level=0)

    with open(md_file, "r", encoding="utf-8") as f:
        lines = f.readlines()

    for line in lines:
        stripped = line.strip()

        if stripped.startswith("# "):
            doc.add_heading(stripped[2:], level=1)
        elif stripped.startswith("## "):
            doc.add_heading(stripped[3:], level=2)
        elif stripped and not stripped.startswith("#") and not stripped.startswith("!"):
            doc.add_paragraph(stripped)

    doc.save(str(docx_file))
    print(f"DOCX created: {docx_path}")

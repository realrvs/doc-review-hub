"""Extract comments from DOCX files."""

import json
import re
import sys
from docx import Document
from pathlib import Path


def extract_docx_comments(docx_path: str) -> list:
    """Extract comments from DOCX with anchor-based binding."""
    doc = Document(docx_path)
    comments = []

    if hasattr(doc, "comments") and doc.comments:
        for comment in doc.comments:
            bound_text = ""
            for para in doc.paragraphs:
                for run in para.runs:
                    xml = run._element.xml
                    if "commentReference" in xml:
                        match = re.search(r'w:id="(\d+)"', xml)
                        if match and int(match.group(1)) == comment.comment_id:
                            bound_text = para.text.strip()
                            break
                if bound_text:
                    break

            comments.append({
                "text": comment.text,
                "author": comment.author if comment.author else "Unknown",
                "anchor": bound_text,  # Anchor-based binding
                "bound_to": bound_text,
            })

    return comments


def rebind_comments_to_md(comments: list, md_path: str) -> list:
    """Re-bind comments to Markdown document using anchor text."""
    if not md_path or not Path(md_path).exists():
        for comment in comments:
            comment["line_number"] = None
            comment["rebound"] = False
        return comments

    with open(md_path, "r", encoding="utf-8") as f:
        md_lines = f.readlines()

    # Build lookup: anchor text -> line number
    anchor_map = {}
    for i, line in enumerate(md_lines):
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and not stripped.startswith("!"):
            anchor_map[stripped] = i + 1

    for comment in comments:
        anchor = comment.get("anchor", "")
        if anchor and anchor in anchor_map:
            comment["line_number"] = anchor_map[anchor]
            comment["rebound"] = True
        else:
            comment["line_number"] = None
            comment["rebound"] = False

    return comments


def run(files: list, output: str, md_path: str = None) -> None:
    """Extract comments from DOCX files with graceful fallback and anchor rebinding."""
    all_comments = []
    errors = []

    if not files:
        print("No files provided. Creating empty output.")
        with open(output, "w", encoding="utf-8") as f:
            json.dump([], f, ensure_ascii=False, indent=2)
        print(f"Saved to: {output}")
        return

    for file_path in files:
        path = Path(file_path)

        if not path.exists():
            print(f"Warning: File '{file_path}' not found, skipping")
            errors.append(f"File not found: {file_path}")
            continue

        if path.suffix == ".docx":
            print(f"DOCX: {file_path}")
            try:
                comments = extract_docx_comments(str(path))
                for c in comments:
                    c["source"] = file_path
                    c["format"] = "docx"
                    all_comments.append(c)
                print(f"  Found: {len(comments)} comments")
            except Exception as e:
                print(f"  Error reading {file_path}: {e}")
                errors.append(f"DOCX error: {file_path}: {e}")

        else:
            print(f"Warning: Unsupported format '{file_path}', skipping")
            errors.append(f"Unsupported format: {file_path}")

    # Re-bind comments to Markdown using anchor text
    if md_path:
        all_comments = rebind_comments_to_md(all_comments, md_path)

    with open(output, "w", encoding="utf-8") as f:
        json.dump(all_comments, f, ensure_ascii=False, indent=2)

    print(f"\nTotal: {len(all_comments)} comments")
    if errors:
        print(f"Warnings: {len(errors)}")
        for err in errors:
            print(f"  - {err}")
    print(f"Saved to: {output}")

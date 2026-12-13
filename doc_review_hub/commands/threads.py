"""CLI facade for thread-based comment pipeline.

Provides unified interface for the comment discussion pipeline:
  export — extract comments from DOCX to threads.yaml
  merge  — merge new DOCX comments into existing threads.yaml
  apply  — apply threads.yaml to DOCX (create live Word comments)
  render — generate comments_register.md from threads.yaml

Also provides:
  init   — scaffold project structure
"""

import click
import sys
from pathlib import Path


def _ensure_threads_yaml(yaml_path: str, ctx: click.Context) -> str:
    """Ensure threads.yaml exists, create empty if not."""
    path = Path(yaml_path)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("threads: []\n", encoding="utf-8")
        ctx.get_current_context().echo(
            f"Created empty {yaml_path}", fg="yellow"
        )
    return str(path)


@click.group()
@click.pass_context
def threads(ctx):
    """Thread-based comment pipeline (export/merge/apply/render)."""
    pass


@threads.command()
@click.option("-d", "--docx", required=True, help="Input DOCX file")
@click.option("-y", "--yaml", default="comments/threads.yaml", help="Output threads.yaml path")
@click.option("--md", default=None, help="Output comments_export.md path")
@click.option("--dry-run", is_flag=True, help="Show what would be done")
@click.pass_context
def export(ctx, docx, yaml, md, dry_run):
    """Export comments from DOCX to threads.yaml.

    Extracts comments from DOCX, binds them to anchor text,
    and saves structured discussion threads.
    """
    from scripts.export_comments_to_md import (
        extract_comments_from_docx,
        build_comment_tree,
        generate_yaml,
        generate_md,
    )

    click.echo(f"Exporting comments from {docx}...")

    comments = extract_comments_from_docx(docx)
    click.echo(f"  Found {len(comments)} comments")

    if not comments:
        click.echo("  No comments found.")
        return

    # Build comment tree (chains)
    chains = build_comment_tree(comments)
    click.echo(f"  Built {len(chains)} comment chains")

    # Save YAML
    yaml_path = _ensure_threads_yaml(yaml, ctx)
    generate_yaml(chains, yaml_path)
    click.echo(f"  Saved to {yaml_path}")

    # Save MD
    if md:
        generate_md(chains, md)
        click.echo(f"  Saved to {md}")


@threads.command()
@click.option("-d", "--docx", required=True, help="Input DOCX file")
@click.option("-y", "--yaml", default="comments/threads.yaml", help="threads.yaml to update")
@click.option("--dry-run", is_flag=True, help="Show what would be merged")
@click.pass_context
def merge(ctx, docx, yaml, dry_run):
    """Merge new DOCX comments into existing threads.yaml.

    Uses w:id for deterministic matching:
    1. w:id → exact match (update entry)
    2. anchor + author + timestamp → probable match (create entry)
    3. anchor + text (fuzzy) → fallback (with warning)
    """
    from scripts.merge_comments import merge_docx_into_yaml

    yaml_path = _ensure_threads_yaml(yaml, ctx)
    click.echo(f"Merging {docx} into {yaml_path}...")

    result = merge_docx_into_yaml(docx, yaml_path, dry_run=dry_run)

    click.echo(f"  Updated: {result['updated']} entries")
    click.echo(f"  Added: {result['added']} entries")
    click.echo(f"  Orphaned: {result['orphaned']} entries")

    if result.get("warnings"):
        for w in result["warnings"]:
            click.echo(f"  ⚠ {w}", fg="yellow")


@threads.command()
@click.option("-d", "--docx", required=True, help="Input DOCX file")
@click.option("-y", "--yaml", required=True, help="threads.yaml to apply")
@click.option("-o", "--output", required=True, help="Output DOCX file")
@click.pass_context
def apply(ctx, docx, yaml, output):
    """Apply threads.yaml to DOCX (create live Word comments).

    Reads comment threads and creates actual Word comment bubbles
    in the output DOCX.
    """
    from scripts.apply_comments import apply_from_yaml

    click.echo(f"Applying {yaml} to {docx}...")

    applied, skipped, orphaned = apply_from_yaml(docx, yaml, output)

    click.echo(f"  Applied: {applied} comments")
    click.echo(f"  Skipped: {skipped} comments")
    click.echo(f"  Orphaned: {orphaned} comments")
    click.echo(f"  Saved to {output}")


@threads.command()
@click.option("-y", "--yaml", default="comments/threads.yaml", help="threads.yaml to render")
@click.option("-o", "--output", default="comments_register.md", help="Output register path")
def render(yaml, output):
    """Generate comments_register.md from threads.yaml.

    Creates a markdown table with all comment threads, authors,
    statuses, and anchor text for easy review.
    """
    from scripts.render_register import render_register

    click.echo(f"Rendering register from {yaml}...")

    render_register(yaml, output)
    click.echo(f"  Saved to {output}")


# --- Init command ---

@threads.command(name="init")
@click.argument("project_dir", default=".", type=click.Path())
@click.pass_context
def init(ctx, project_dir, **kwargs):
    """Scaffold a new doc-review-hub project.

    Creates the standard directory structure:
      text.md          — empty Markdown document
      comments/        — comments directory
      comments/threads.yaml — empty threads
      config.yaml      — default configuration
    """
    path = Path(project_dir)

    click.echo(f"Initializing doc-review-hub in {path}...")

    # Create directories
    (path / "comments").mkdir(exist_ok=True)

    # Create empty threads.yaml
    threads_file = path / "comments" / "threads.yaml"
    if not threads_file.exists():
        threads_file.write_text(
            "threads: []\n", encoding="utf-8"
        )
        click.echo(f"  Created {threads_file}")

    # Create default config.yaml
    config_file = path / "config.yaml"
    if not config_file.exists():
        config_file.write_text(
            "# doc-review-hub configuration\n"
            "markdown_file: text.md\n"
            "docx_output: text.docx\n"
            "comments_dir: comments\n"
            "unified_output: comments/unified.json\n",
            encoding="utf-8"
        )
        click.echo(f"  Created {config_file}")

    # Create empty text.md
    md_file = path / "text.md"
    if not md_file.exists():
        md_file.write_text(
            "# Document Title\n\n"
            "Start writing your document here.\n"
            "\n"
            "> [!COMMENT] Author, 2024-06-10\n"
            "> Comment text goes here.\n"
            ">\n"
            "> Status: open\n",
            encoding="utf-8"
        )
        click.echo(f"  Created {md_file}")

    click.echo("Done! Run `md-review threads export --docx your.docx` to start.")


def register(cli_ctx):
    """Register the threads group with the main CLI context."""
    cli_ctx.add_command(threads, "threads")

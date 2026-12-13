"""CLI interface for doc-review-hub."""

import click
import sys
from pathlib import Path

try:
    from doc_review_hub.commands import docx, extract, threads
    from doc_review_hub.config import load_config
except ImportError:
    click.echo("Error: doc-review-hub package not installed. Run: pip install -e .")
    sys.exit(1)


@click.group()
@click.option("-c", "--config", default=None, help="Path to config.yaml")
@click.pass_context
def main(ctx, config):
    """doc-review-hub: Document review with visible comments and CI integration."""
    ctx.ensure_object(dict)
    ctx.obj["config"] = load_config(config)


@main.command()
@click.option("-i", "--input", default=None, help="Input Markdown file")
@click.option("-o", "--output", default=None, help="Output DOCX file")
@click.pass_context
def docx_cmd(ctx, input, output):
    """Generate DOCX from Markdown."""
    config = ctx.obj["config"]
    md_path = input or config["markdown_file"]
    docx_path = output or config["docx_output"]
    docx.generate(md_path, docx_path)


@main.command()
@click.argument("files", nargs=-1, required=True)
@click.option("-o", "--output", default=None, help="Output JSON file")
@click.pass_context
def extract(ctx, files, output):
    """Extract comments from DOCX files."""
    config = ctx.obj["config"]
    out_path = output or config["unified_output"]
    extract.run(list(files), out_path)


# Aliases
main.add_command(docx_cmd, "docx")
main.add_command(extract, "extract")

# Register threads group
threads.register(main)


if __name__ == "__main__":
    main()

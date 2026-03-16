#!/usr/bin/env python3
"""
fabric2obsidian - Convert Fabric AI patterns to Obsidian Web Clipper templates.

Reads fabric pattern system.md files and outputs Obsidian Web Clipper JSON templates
that use the Interpreter (AI prompt) feature to process web content.
"""

import json
import os
import re
import sys
import argparse
from pathlib import Path


def read_system_prompt(pattern_path: str) -> str:
    """Read the system.md file from a fabric pattern directory."""
    system_md = Path(pattern_path) / "system.md"
    if not system_md.exists():
        raise FileNotFoundError(f"No system.md found in {pattern_path}")
    return system_md.read_text().strip()


def extract_pattern_name(path: str) -> str:
    """Extract a human-readable name from the pattern directory name."""
    name = Path(path).name
    # Convert snake_case to Title Case
    return name.replace("_", " ").title()


def strip_input_section(prompt: str) -> str:
    """Remove the trailing INPUT: section from a fabric prompt.

    The web page content will be provided via the Obsidian Web Clipper's
    context field instead.
    """
    # Remove trailing INPUT/INPUT: lines and any # INPUT header
    prompt = re.sub(r'\n+#\s*INPUT:?\s*\n+INPUT:?\s*$', '', prompt, flags=re.IGNORECASE)
    prompt = re.sub(r'\n+INPUT:?\s*$', '', prompt, flags=re.IGNORECASE)
    return prompt.strip()


def build_clipper_template(
    pattern_name: str,
    system_prompt: str,
    vault_path: str = "Clippings",
    behavior: str = "create",
    triggers: list = None,
    model_context_limit: int = 8000,
) -> dict:
    """Convert a fabric system prompt into an Obsidian Web Clipper template JSON.

    The key insight: Obsidian Web Clipper's Interpreter feature lets you embed
    AI prompts directly in templates using {{"prompt"}} syntax. We embed the
    entire fabric system prompt as the AI instruction, and feed the web page
    content via the template's `context` field.
    """
    clean_prompt = strip_input_section(system_prompt)

    # Escape any double quotes and curly braces in the prompt for embedding
    # in the {{"..."}} prompt variable
    escaped_prompt = clean_prompt.replace('\\', '\\\\').replace('"', '\\"')

    # Build the AI prompt variable that will be processed by the Interpreter.
    # We instruct the AI with the full fabric system prompt and tell it to
    # process the provided page content accordingly.
    ai_prompt = (
        f"You are given a web page's content. Follow these instructions exactly:\\n\\n"
        f"{escaped_prompt}"
    )

    template = {
        "schemaVersion": "0.1.0",
        "name": f"Fabric: {pattern_name}",
        "behavior": behavior,
        "noteNameFormat": "{{date|date:\"YYYY-MM-DD\"}} {{title|safe_name}}",
        "path": vault_path,
        "context": f"{{{{selectorHtml:body|markdown|strip_md|slice:0,{model_context_limit}|trim}}}}",
        "properties": [
            {
                "name": "source",
                "value": "{{url}}",
                "type": "text"
            },
            {
                "name": "author",
                "value": "{{author}}",
                "type": "text"
            },
            {
                "name": "published",
                "value": "{{published}}",
                "type": "text"
            },
            {
                "name": "clipped",
                "value": "{{date|date:\"YYYY-MM-DD\"}}",
                "type": "text"
            },
            {
                "name": "tags",
                "value": "{{\"an array of 3-5 single-word topic tags for this content, as comma separated values\"}}",
                "type": "multitext"
            },
            {
                "name": "fabric_pattern",
                "value": pattern_name.lower().replace(" ", "_"),
                "type": "text"
            }
        ],
        "triggers": triggers or [],
        "noteContentFormat": (
            f"# {{{{title}}}}\n\n"
            f"> [!info] Source\n"
            f"> {{{{url}}}}\n"
            f"> Author: {{{{author}}}}\n\n"
            f"{{{{\"{ai_prompt}\"}}}}"
        )
    }

    return template


def convert_pattern(pattern_path: str, **kwargs) -> dict:
    """Convert a single fabric pattern directory to a clipper template."""
    name = extract_pattern_name(pattern_path)
    prompt = read_system_prompt(pattern_path)
    return build_clipper_template(name, prompt, **kwargs)


def convert_all_patterns(patterns_dir: str, output_dir: str, **kwargs):
    """Convert all fabric patterns in a directory to clipper templates."""
    patterns_path = Path(patterns_dir)
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    converted = 0
    errors = []

    for pattern_dir in sorted(patterns_path.iterdir()):
        if not pattern_dir.is_dir():
            continue
        system_md = pattern_dir / "system.md"
        if not system_md.exists():
            continue

        try:
            template = convert_pattern(str(pattern_dir), **kwargs)
            out_file = output_path / f"{pattern_dir.name}.json"
            out_file.write_text(json.dumps(template, indent=2, ensure_ascii=False))
            converted += 1
        except Exception as e:
            errors.append((pattern_dir.name, str(e)))

    return converted, errors


def main():
    parser = argparse.ArgumentParser(
        description="Convert Fabric AI patterns to Obsidian Web Clipper templates"
    )
    subparsers = parser.add_subparsers(dest="command", help="Command to run")

    # Convert a single pattern
    single = subparsers.add_parser("convert", help="Convert a single pattern")
    single.add_argument("pattern_path", help="Path to fabric pattern directory")
    single.add_argument("-o", "--output", help="Output JSON file (default: stdout)")
    single.add_argument("--vault-path", default="Clippings", help="Obsidian vault path")
    single.add_argument("--context-limit", type=int, default=8000,
                        help="Max characters of page content to send to AI")

    # Batch convert all patterns
    batch = subparsers.add_parser("batch", help="Convert all patterns in a directory")
    batch.add_argument("patterns_dir", help="Path to fabric patterns directory")
    batch.add_argument("-o", "--output-dir", default="templates",
                       help="Output directory for JSON templates")
    batch.add_argument("--vault-path", default="Clippings", help="Obsidian vault path")
    batch.add_argument("--context-limit", type=int, default=8000,
                        help="Max characters of page content to send to AI")

    # List available patterns
    ls = subparsers.add_parser("list", help="List available patterns")
    ls.add_argument("patterns_dir", help="Path to fabric patterns directory")

    args = parser.parse_args()

    if args.command == "convert":
        template = convert_pattern(
            args.pattern_path,
            vault_path=args.vault_path,
            model_context_limit=args.context_limit,
        )
        output = json.dumps(template, indent=2, ensure_ascii=False)
        if args.output:
            Path(args.output).write_text(output)
            print(f"Written to {args.output}")
        else:
            print(output)

    elif args.command == "batch":
        converted, errors = convert_all_patterns(
            args.patterns_dir,
            args.output_dir,
            vault_path=args.vault_path,
            model_context_limit=args.context_limit,
        )
        print(f"Converted {converted} patterns to {args.output_dir}/")
        if errors:
            print(f"\n{len(errors)} errors:")
            for name, err in errors:
                print(f"  {name}: {err}")

    elif args.command == "list":
        patterns_path = Path(args.patterns_dir)
        for d in sorted(patterns_path.iterdir()):
            if d.is_dir() and (d / "system.md").exists():
                print(d.name)

    else:
        parser.print_help()


if __name__ == "__main__":
    main()

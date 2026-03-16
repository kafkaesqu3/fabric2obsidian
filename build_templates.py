#!/usr/bin/env python3
"""
Build refined Obsidian Web Clipper templates from Fabric patterns.

These templates use conditional logic to work in both:
- Browser extension (preset variables like {{title}}, {{author}} work)
- CLI/API testing (falls back to CSS selector extraction)

The AI prompt is embedded as a {{"..."}} prompt variable for the Interpreter.
"""

import json
import os
from pathlib import Path

FABRIC_PATTERNS_DIR = os.environ.get(
    "FABRIC_PATTERNS_DIR",
    "/tmp/fabric_repo/data/patterns"
)


def read_pattern(name: str) -> str:
    """Read a fabric pattern's system.md, stripping the INPUT section."""
    path = Path(FABRIC_PATTERNS_DIR) / name / "system.md"
    text = path.read_text().strip()
    # Strip trailing INPUT section
    import re
    text = re.sub(r'\n+#\s*INPUT:?\s*\n+INPUT:?\s*$', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\n+INPUT:?\s*$', '', text, flags=re.IGNORECASE)
    # Also strip {{input}} placeholder used by some patterns
    text = re.sub(r'\{\{input\}\}\s*$', '', text, flags=re.IGNORECASE)
    return text.strip()


def escape_for_prompt(text: str) -> str:
    """Escape text for embedding inside a {{"..."}} prompt variable."""
    return text.replace('\\', '\\\\').replace('"', '\\"')


def build_template(
    name: str,
    fabric_pattern: str,
    description: str = "",
    vault_path: str = "Clippings",
    triggers: list = None,
    context_limit: int = 8000,
    extra_properties: list = None,
) -> dict:
    """Build a refined template with selector fallbacks."""
    prompt_text = read_pattern(fabric_pattern)
    escaped = escape_for_prompt(prompt_text)

    ai_instruction = (
        f"You are given a web page's content. Follow these instructions exactly:\\n\\n"
        f"{escaped}"
    )

    # Build noteContentFormat with conditional fallbacks
    note_content = (
        # Title with fallback
        "# {% if title %}{{title}}{% else %}{{selector:title}}{% endif %}\n\n"
        # Source info callout
        "> [!info] Source\n"
        "> {{url}}\n"
        "> Author: {% if author %}{{author}}{% else %}{{selector:meta[name=\"author\"]?content}}{% endif %}\n"
        "> Published: {% if published %}{{published}}{% else %}{{selector:meta[name=\"article:published_time\"]?content}}{% endif %}\n\n"
        # AI-processed content
        f"{{{{\"{ai_instruction}\"}}}}"
    )

    # Build properties with selector fallbacks
    properties = [
        {
            "name": "source",
            "value": "{{url}}",
            "type": "text"
        },
        {
            "name": "author",
            "value": "{% if author %}{{author}}{% else %}{{selector:meta[name=\"author\"]?content}}{% endif %}",
            "type": "text"
        },
        {
            "name": "published",
            "value": "{% if published %}{{published}}{% else %}{{selector:meta[name=\"article:published_time\"]?content}}{% endif %}",
            "type": "text"
        },
        {
            "name": "description",
            "value": "{% if description %}{{description}}{% else %}{{selector:meta[name=\"description\"]?content}}{% endif %}",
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
            "value": fabric_pattern,
            "type": "text"
        },
    ]

    if extra_properties:
        properties.extend(extra_properties)

    # Build context with selector-based extraction (works everywhere)
    # Use <body> which always exists — defuddle handles content extraction
    # in the browser, but for CLI we need a reliable fallback
    context = f"{{{{selectorHtml:body|markdown|slice:0,{context_limit}|trim}}}}"

    template = {
        "schemaVersion": "0.1.0",
        "name": name,
        "behavior": "create",
        "noteNameFormat": "{{date|date:\"YYYY-MM-DD\"}} {% if title %}{{title|safe_name}}{% else %}{{selector:title|safe_name}}{% endif %}",
        "path": vault_path,
        "context": context,
        "properties": properties,
        "triggers": triggers or [],
        "noteContentFormat": note_content,
    }

    return template


def main():
    output_dir = Path("other-templates")
    output_dir.mkdir(exist_ok=True)

    templates = [
        {
            "name": "Fabric: Summarize",
            "fabric_pattern": "summarize",
            "description": "One-sentence summary + 10 main points + 5 takeaways",
        },
        {
            "name": "Fabric: Extract Wisdom",
            "fabric_pattern": "extract_wisdom",
            "description": "Deep extraction: ideas, insights, quotes, habits, facts, recommendations",
        },
        {
            "name": "Fabric: Extract Article Wisdom",
            "fabric_pattern": "extract_article_wisdom",
            "description": "Streamlined wisdom extraction for articles",
            "triggers": ["schema:@Article", "schema:@BlogPosting", "schema:@NewsArticle"],
        },
        {
            "name": "Fabric: Extract Main Idea",
            "fabric_pattern": "extract_main_idea",
            "description": "Ultra-minimal: main idea + recommendation (15 words each)",
        },
        {
            "name": "Fabric: Micro Summary",
            "fabric_pattern": "create_micro_summary",
            "description": "Compact: 1 sentence + 3 points + 3 takeaways",
        },
        {
            "name": "Fabric: Rate Content",
            "fabric_pattern": "rate_content",
            "description": "Labels + S/A/B/C/D tier rating + quality score",
            "extra_properties": [
                {
                    "name": "content_rating",
                    "value": "{{\"Rate this content S/A/B/C/D tier based on idea density and quality. Return ONLY the tier letter.\"}}",
                    "type": "text"
                },
                {
                    "name": "content_score",
                    "value": "{{\"Rate this content quality from 1-100 based on idea density and insight quality. Return ONLY the number.\"}}",
                    "type": "text"
                },
            ],
        },
        {
            "name": "Fabric: YouTube Summary",
            "fabric_pattern": "youtube_summary",
            "description": "Timestamped video summary",
            "vault_path": "Clippings/YouTube",
            "triggers": [
                "https://www.youtube.com/watch",
                "https://youtu.be/",
                "https://m.youtube.com/watch",
            ],
            "context_limit": 12000,
        },
        {
            "name": "Fabric: Extract Insights",
            "fabric_pattern": "extract_insights",
            "description": "10 eight-word insight bullets",
        },
        {
            "name": "Fabric: Analyze Claims",
            "fabric_pattern": "analyze_claims",
            "description": "Analyze and rate claims, evidence, and logical fallacies",
        },
        {
            "name": "Fabric: Extract Recommendations",
            "fabric_pattern": "extract_recommendations",
            "description": "Extract actionable recommendations from content",
        },
        {
            "name": "Fabric: Create Flash Cards",
            "fabric_pattern": "create_flash_cards",
            "description": "Generate Anki-style flash cards from content",
        },
        {
            "name": "Fabric: Explain Terms",
            "fabric_pattern": "explain_terms",
            "description": "Explain technical terms and jargon found in content",
        },
        {
            "name": "Fabric: Find Logical Fallacies",
            "fabric_pattern": "find_logical_fallacies",
            "description": "Identify logical fallacies in arguments",
        },
        {
            "name": "Fabric: Extract References",
            "fabric_pattern": "extract_references",
            "description": "Extract all references, citations, and sources mentioned",
        },
        {
            "name": "Fabric: Summarize Newsletter",
            "fabric_pattern": "summarize_newsletter",
            "description": "Summarize newsletter content",
        },
        {
            "name": "Fabric: Extract Book Recommendations",
            "fabric_pattern": "extract_book_recommendations",
            "description": "Extract book recommendations from content",
        },
        {
            "name": "Fabric: Analyze Paper",
            "fabric_pattern": "analyze_paper",
            "description": "Analyze academic/research papers",
        },
        {
            "name": "Fabric: Explain Code",
            "fabric_pattern": "explain_code",
            "description": "Explain code found on the page",
        },
        {
            "name": "Fabric: Extract Core Message",
            "fabric_pattern": "extract_core_message",
            "description": "Extract the core message from any content",
        },
        {
            "name": "Fabric: Compare and Contrast",
            "fabric_pattern": "compare_and_contrast",
            "description": "Compare and contrast ideas presented in content",
        },
    ]

    built = 0
    errors = []
    for t in templates:
        pattern = t["fabric_pattern"]
        try:
            template = build_template(**t)
            out_file = output_dir / f"{pattern}.json"
            out_file.write_text(json.dumps(template, indent=2, ensure_ascii=False))
            built += 1
            print(f"  OK  {pattern}")
        except Exception as e:
            errors.append((pattern, str(e)))
            print(f"  ERR {pattern}: {e}")

    print(f"\nBuilt {built} templates in {output_dir}/")
    if errors:
        print(f"{len(errors)} errors:")
        for name, err in errors:
            print(f"  {name}: {err}")


if __name__ == "__main__":
    main()

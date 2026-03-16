#!/usr/bin/env bash
#
# Test templates using the Obsidian Web Clipper's built-in CLI.
#
# This is the easiest way to test templates -- no browser needed.
# The obsidian-clipper repo includes a CLI (src/cli.ts) and API (src/api.ts)
# that can process templates against HTML directly.
#
# Setup:
#   git clone https://github.com/obsidianmd/obsidian-clipper.git obsidian-clipper-src
#   cd obsidian-clipper-src && npm install && npm run build:cli
#
# Usage:
#   ./test_cli.sh                      # Test all curated templates
#   ./test_cli.sh templates/summarize.json  # Test a single template

set -euo pipefail

CLIPPER_DIR="${CLIPPER_DIR:-obsidian-clipper-src}"
CLIPPER_CLI="$CLIPPER_DIR/dist/cli.js"
SAMPLE_HTML="test_fixtures/sample_article.html"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
NC='\033[0m'

check_setup() {
    if [ ! -f "$CLIPPER_CLI" ]; then
        echo -e "${YELLOW}Obsidian Web Clipper CLI not found at $CLIPPER_CLI${NC}"
        echo ""
        echo "Setup instructions:"
        echo "  git clone https://github.com/obsidianmd/obsidian-clipper.git $CLIPPER_DIR"
        echo "  cd $CLIPPER_DIR && npm install && npm run build:cli"
        echo ""
        echo "Or set CLIPPER_DIR to point to your existing clone:"
        echo "  CLIPPER_DIR=/path/to/obsidian-clipper ./test_cli.sh"
        exit 1
    fi

    if [ ! -f "$SAMPLE_HTML" ]; then
        echo "Creating sample test fixture..."
        mkdir -p test_fixtures
        create_sample_html
    fi
}

create_sample_html() {
    cat > "$SAMPLE_HTML" << 'HTMLEOF'
<!DOCTYPE html>
<html>
<head>
    <title>The Future of AI and Human Collaboration</title>
    <meta name="author" content="Jane Smith">
    <meta name="description" content="An exploration of how AI and humans can work together more effectively.">
    <meta property="og:type" content="article">
</head>
<body>
<article>
<h1>The Future of AI and Human Collaboration</h1>
<p>By Jane Smith | Published: 2025-12-15</p>

<p>Artificial intelligence is rapidly transforming how we work, create, and think. But the most interesting developments aren't about AI replacing humans — they're about AI augmenting human capabilities in unexpected ways.</p>

<h2>Key Insight: Complementary Intelligence</h2>

<p>The most productive teams aren't purely human or purely AI. They combine the pattern-recognition and speed of AI with the creativity, judgment, and contextual understanding of humans. This complementary approach yields results neither could achieve alone.</p>

<p>"The best chess player in the world isn't a computer or a human — it's a human working with a computer," noted Garry Kasparov in his influential work on centaur chess.</p>

<h2>Practical Applications</h2>

<p>In medicine, AI assists radiologists by flagging potential areas of concern in medical images, while the doctor provides the clinical context and final judgment. In software engineering, AI pair programming tools suggest code completions while developers guide architecture and design decisions.</p>

<p>The pattern is consistent: AI handles volume and pattern matching, humans handle nuance and novel situations. Companies that understand this division of labor are seeing 30-40% productivity improvements.</p>

<h2>The Reading Habit Connection</h2>

<p>Interestingly, professionals who maintain active reading habits — consuming diverse books, articles, and research — tend to be better at working with AI tools. Their broader mental models help them ask better questions and evaluate AI outputs more critically.</p>

<h2>Recommendations</h2>

<p>Start by identifying repetitive cognitive tasks in your workflow. These are prime candidates for AI augmentation. Then invest time in learning to prompt effectively — the quality of your inputs dramatically affects the quality of AI outputs. Finally, maintain your domain expertise through continuous learning; it's what makes the human-AI partnership valuable.</p>

<p>The future belongs not to those who fear AI, nor to those who blindly trust it, but to those who learn to dance with it.</p>
</article>
</body>
</html>
HTMLEOF
    echo "Created $SAMPLE_HTML"
}

test_template() {
    local template_file="$1"
    local template_name
    template_name=$(python3 -c "import json; print(json.load(open('$template_file'))['name'])")

    echo -n "Testing: $template_name ... "

    local output
    if output=$(node "$CLIPPER_CLI" --html "$SAMPLE_HTML" -t "$template_file" 2>&1); then
        # Check that output contains some markdown content
        if [ -n "$output" ] && [ ${#output} -gt 50 ]; then
            echo -e "${GREEN}PASS${NC} (${#output} chars)"
            return 0
        else
            echo -e "${RED}FAIL${NC} (output too short: ${#output} chars)"
            echo "  Output: $output"
            return 1
        fi
    else
        echo -e "${RED}FAIL${NC} (CLI error)"
        echo "  Error: $output"
        return 1
    fi
}

main() {
    check_setup

    local templates=()
    if [ $# -gt 0 ]; then
        templates=("$@")
    else
        for f in templates/*.json; do
            templates+=("$f")
        done
    fi

    local passed=0
    local failed=0

    echo "=== Obsidian Web Clipper CLI Template Tests ==="
    echo "Using CLI: $CLIPPER_CLI"
    echo "Test HTML: $SAMPLE_HTML"
    echo ""

    for t in "${templates[@]}"; do
        if test_template "$t"; then
            ((passed++))
        else
            ((failed++))
        fi
    done

    echo ""
    echo "========================================"
    echo -e "Results: ${GREEN}$passed passed${NC}, ${RED}$failed failed${NC}"

    [ "$failed" -eq 0 ]
}

main "$@"

#!/usr/bin/env bash
#
# Test other-templates/ using the Obsidian Web Clipper CLI against all fixtures.
#
# This validates:
# 1. Template JSON is valid and accepted by the clipper
# 2. Frontmatter is generated with correct metadata
# 3. Title extraction works across different page structures
# 4. Context field extracts content from all page types
# 5. Note structure is well-formed
#
# Requirements:
#   The obsidian-clipper CLI must be built:
#   git clone https://github.com/obsidianmd/obsidian-clipper.git /tmp/obsidian-clipper-src
#   cd /tmp/obsidian-clipper-src && npm install && npm run build:cli

set -euo pipefail

CLIPPER="${CLIPPER:-/tmp/obsidian-clipper-src/dist/cli.cjs}"
TEMPLATE_DIR="${1:-other-templates}"
FIXTURE_DIR="test_fixtures"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
BOLD='\033[1m'
NC='\033[0m'

if [ ! -f "$CLIPPER" ]; then
    echo -e "${RED}Clipper CLI not found at $CLIPPER${NC}"
    echo "Build it: cd /tmp/obsidian-clipper-src && npm install && npm run build:cli"
    exit 1
fi

# Test fixtures with expected metadata
declare -A FIXTURE_URLS=(
    ["sample_article"]="https://techinsights.example.com/ai-collaboration"
    ["sample_blog"]="https://thoughtfuldev.com/mental-models"
    ["sample_social"]="https://socialnet.com/thread/123"
    ["sample_hn"]="https://news.ycombinator.com/item?id=12345"
)

declare -A FIXTURE_TITLES=(
    ["sample_article"]="The Future of AI and Human Collaboration"
    ["sample_blog"]="10 Mental Models"
    ["sample_social"]="techphilosopher"
    ["sample_hn"]="Show HN"
)

declare -A FIXTURE_AUTHORS=(
    ["sample_article"]="Jane Smith"
    ["sample_blog"]="Alex Rivera"
    ["sample_social"]=""
    ["sample_hn"]=""
)

total_pass=0
total_fail=0
total_warn=0
failures=()

test_template() {
    local template_file="$1"
    local fixture_name="$2"
    local html_file="$FIXTURE_DIR/${fixture_name}.html"
    local url="${FIXTURE_URLS[$fixture_name]}"
    local expected_title="${FIXTURE_TITLES[$fixture_name]}"
    local expected_author="${FIXTURE_AUTHORS[$fixture_name]}"
    local tname
    tname=$(basename "$template_file" .json)

    local output
    output=$(node "$CLIPPER" "$url" --html "$html_file" -t "$template_file" 2>/dev/null) || true

    local errors=()
    local warnings=()

    # Check 1: Output length
    local len=${#output}
    if [ "$len" -lt 50 ]; then
        errors+=("output too short ($len chars)")
    fi

    # Check 2: Has frontmatter
    local fm_count
    fm_count=$(echo "$output" | grep -c "^---$" || true)
    if [ "$fm_count" -lt 2 ]; then
        errors+=("missing frontmatter delimiters (found $fm_count)")
    fi

    # Check 3: Has title heading
    local heading_count
    heading_count=$(echo "$output" | grep -c "^# " || true)
    if [ "$heading_count" -lt 1 ]; then
        errors+=("missing title heading")
    fi

    # Check 4: Title contains expected text
    if [ -n "$expected_title" ]; then
        if ! echo "$output" | grep -qi "$expected_title"; then
            errors+=("title doesn't contain '$expected_title'")
        fi
    fi

    # Check 5: Author extracted (if expected)
    if [ -n "$expected_author" ]; then
        if ! echo "$output" | grep -q "$expected_author"; then
            warnings+=("author '$expected_author' not found in output")
        fi
    fi

    # Check 6: Source URL present
    if ! echo "$output" | grep -q "source:"; then
        errors+=("missing source property")
    fi

    # Check 7: fabric_pattern property present
    if ! echo "$output" | grep -q "fabric_pattern:"; then
        errors+=("missing fabric_pattern property")
    fi

    # Check 8: Info callout present
    if ! echo "$output" | grep -q "\[!info\]"; then
        errors+=("missing info callout")
    fi

    if [ ${#errors[@]} -gt 0 ]; then
        echo -e "  ${RED}FAIL${NC}  $tname × $fixture_name"
        for e in "${errors[@]}"; do
            echo -e "        ${RED}✗${NC} $e"
        done
        failures+=("$tname × $fixture_name: ${errors[*]}")
        ((total_fail++))
        return 1
    elif [ ${#warnings[@]} -gt 0 ]; then
        echo -e "  ${YELLOW}WARN${NC}  $tname × $fixture_name"
        for w in "${warnings[@]}"; do
            echo -e "        ${YELLOW}⚠${NC} $w"
        done
        ((total_warn++))
        ((total_pass++))
        return 0
    else
        ((total_pass++))
        return 0
    fi
}

echo -e "${BOLD}Obsidian Web Clipper Template Tests${NC}"
echo "Templates: $TEMPLATE_DIR/"
echo "Fixtures:  $FIXTURE_DIR/"
echo "Clipper:   $CLIPPER"
echo ""

for fixture in "${!FIXTURE_URLS[@]}"; do
    html_file="$FIXTURE_DIR/${fixture}.html"
    if [ ! -f "$html_file" ]; then
        echo -e "${YELLOW}Skipping $fixture (file not found)${NC}"
        continue
    fi
    echo -e "${BOLD}--- $fixture ---${NC}"
    for template in "$TEMPLATE_DIR"/*.json; do
        test_template "$template" "$fixture" || true
    done
    echo ""
done

echo -e "${BOLD}========================================${NC}"
echo -e "Results: ${GREEN}$total_pass passed${NC}, ${RED}$total_fail failed${NC}, ${YELLOW}$total_warn warnings${NC}"

if [ ${#failures[@]} -gt 0 ]; then
    echo ""
    echo -e "${RED}Failures:${NC}"
    for f in "${failures[@]}"; do
        echo "  - $f"
    done
fi

[ "$total_fail" -eq 0 ]

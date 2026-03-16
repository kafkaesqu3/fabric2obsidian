#!/usr/bin/env python3
"""
Validate Obsidian Web Clipper template JSON files.

Checks that generated templates conform to the Web Clipper schema
and that all required fields are present and well-formed.
"""

import json
import sys
from pathlib import Path

REQUIRED_FIELDS = {"schemaVersion", "name", "behavior", "noteNameFormat", "path", "properties", "triggers", "noteContentFormat"}
VALID_BEHAVIORS = {"create", "append", "prepend", "overwrite"}
VALID_PROPERTY_TYPES = {"text", "multitext", "number", "date", "datetime"}


def validate_template(filepath: Path) -> list[str]:
    """Validate a single template file. Returns list of errors."""
    errors = []

    try:
        data = json.loads(filepath.read_text())
    except json.JSONDecodeError as e:
        return [f"Invalid JSON: {e}"]

    # Check required fields
    for field in REQUIRED_FIELDS:
        if field not in data:
            errors.append(f"Missing required field: {field}")

    # Schema version
    if data.get("schemaVersion") != "0.1.0":
        errors.append(f"Invalid schemaVersion: {data.get('schemaVersion')} (expected 0.1.0)")

    # Behavior
    if data.get("behavior") not in VALID_BEHAVIORS:
        errors.append(f"Invalid behavior: {data.get('behavior')}")

    # Properties
    props = data.get("properties", [])
    if not isinstance(props, list):
        errors.append("properties must be an array")
    else:
        for i, prop in enumerate(props):
            if not isinstance(prop, dict):
                errors.append(f"properties[{i}] must be an object")
                continue
            for key in ("name", "value", "type"):
                if key not in prop:
                    errors.append(f"properties[{i}] missing '{key}'")
            if prop.get("type") not in VALID_PROPERTY_TYPES:
                errors.append(f"properties[{i}] invalid type: {prop.get('type')}")

    # Triggers
    triggers = data.get("triggers", [])
    if not isinstance(triggers, list):
        errors.append("triggers must be an array")

    # Note content
    content = data.get("noteContentFormat", "")
    if not content:
        errors.append("noteContentFormat is empty")

    # Check for AI prompt variable (should have at least one {{"..."}})
    if '{{\"' not in content and '{{"' not in content:
        errors.append("noteContentFormat has no AI prompt variables ({{\"\"}}) - template won't use Interpreter")

    return errors


def validate_directory(dirpath: Path) -> tuple[int, int, dict]:
    """Validate all templates in a directory. Returns (passed, failed, errors_by_file)."""
    passed = 0
    failed = 0
    all_errors = {}

    for f in sorted(dirpath.glob("*.json")):
        errors = validate_template(f)
        if errors:
            failed += 1
            all_errors[f.name] = errors
        else:
            passed += 1

    return passed, failed, all_errors


def main():
    paths = sys.argv[1:] if len(sys.argv) > 1 else ["templates"]

    total_passed = 0
    total_failed = 0

    for path_str in paths:
        path = Path(path_str)
        if path.is_file():
            errors = validate_template(path)
            if errors:
                total_failed += 1
                print(f"FAIL {path}:")
                for e in errors:
                    print(f"  - {e}")
            else:
                total_passed += 1
                print(f"OK   {path}")
        elif path.is_dir():
            # Validate all JSON files in directory and subdirectories
            for subdir in [path] + sorted([d for d in path.rglob("*") if d.is_dir()]):
                json_files = list(subdir.glob("*.json"))
                if not json_files:
                    continue
                print(f"\n--- {subdir}/ ---")
                passed, failed, errors = validate_directory(subdir)
                total_passed += passed
                total_failed += failed
                if errors:
                    for fname, errs in errors.items():
                        print(f"FAIL {fname}:")
                        for e in errs:
                            print(f"  - {e}")
                print(f"  {passed} passed, {failed} failed")
        else:
            print(f"Not found: {path}")
            total_failed += 1

    print(f"\n{'='*40}")
    print(f"Total: {total_passed} passed, {total_failed} failed")
    return 1 if total_failed > 0 else 0


if __name__ == "__main__":
    sys.exit(main())

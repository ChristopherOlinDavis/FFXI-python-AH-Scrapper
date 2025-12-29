#!/usr/bin/env python3
"""
Test script to parse the saved HTML file and verify the parser works correctly
"""

import sys
import json
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from ffxi_ah_scraper.parsers.item_parser import ItemParser


def main():
    """Test the parser with saved HTML"""
    html_file = Path(__file__).parent / "data/raw/warrior_die_5477.html"

    if not html_file.exists():
        print(f"Error: HTML file not found: {html_file}")
        return 1

    print("=" * 60)
    print("Testing FFXI AH Parser with Warrior Die HTML")
    print("=" * 60)
    print()

    # Read the HTML file
    with open(html_file, "r", encoding="utf-8") as f:
        html_content = f.read()

    print(f"Loaded HTML file: {html_file}")
    print(f"HTML size: {len(html_content)} bytes")
    print()

    # Parse the HTML
    parser = ItemParser(html_content)
    item_data = parser.extract_item_data()

    # Display results
    print("Extracted Item Data:")
    print("-" * 60)
    print(json.dumps(item_data, indent=2, default=str))
    print()

    # Verify key fields
    print("=" * 60)
    print("Verification:")
    print("-" * 60)

    checks = [
        ("Item ID", item_data.get("item_id"), "5477"),
        ("Item Name", item_data.get("item_name"), "Warrior Die"),
        ("Category", item_data.get("category"), "Dice"),
        ("Has Description", bool(item_data.get("description")), True),
        ("Has Price Data", len(item_data.get("price_data", [])) > 0, True),
        ("Has Stock Data", bool(item_data.get("stock_data")), True),
    ]

    all_passed = True
    for check_name, actual, expected in checks:
        passed = actual == expected
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{status}: {check_name}")
        if not passed:
            print(f"  Expected: {expected}")
            print(f"  Got: {actual}")
            all_passed = False

    print()
    if all_passed:
        print("🎉 All checks passed!")
        return 0
    else:
        print("⚠ Some checks failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())

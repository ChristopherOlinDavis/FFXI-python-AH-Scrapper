#!/usr/bin/env python3
"""
Example: Parse a local HTML file

This example shows how to use the ItemParser to parse a saved HTML file
from ffxiah.com without actually scraping the website.
"""

import sys
import json
from pathlib import Path

# Add parent src directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from ffxi_ah_scraper.parsers.item_parser import ItemParser
from ffxi_ah_scraper.exporters.json_exporter import JSONExporter


def main():
    """Parse a local HTML file and export the data"""
    # Path to the saved HTML file
    html_file = Path(__file__).parent.parent / "data/raw/warrior_die_5477.html"

    if not html_file.exists():
        print(f"Error: HTML file not found: {html_file}")
        print("Please save an item page HTML from ffxiah.com first.")
        return 1

    print("Reading HTML file...")
    with open(html_file, "r", encoding="utf-8") as f:
        html_content = f.read()

    print(f"Parsing {html_file.name}...")
    parser = ItemParser(html_content)
    item_data = parser.extract_item_data()

    print("\n" + "=" * 60)
    print(f"Item: {item_data.get('item_name')}")
    print("=" * 60)
    print(f"ID: {item_data.get('item_id')}")
    print(f"Category: {item_data.get('category')}")
    print(f"Description: {item_data.get('description')[:100]}...")
    print(f"\nStock: {item_data.get('stock_data', {}).get('current_stock')}")
    print(f"Median Price: {item_data.get('stock_data', {}).get('median_price'):,} gil")
    print(f"Price Range: {item_data.get('stock_data', {}).get('min_price'):,} - "
          f"{item_data.get('stock_data', {}).get('max_price'):,} gil")
    print(f"Sales Rate: {item_data.get('stock_data', {}).get('sales_rate')}")
    print(f"\nRecent Sales: {len(item_data.get('price_data', []))} transactions")

    # Export to JSON
    output_dir = Path(__file__).parent.parent / "data/processed"
    output_dir.mkdir(parents=True, exist_ok=True)

    exporter = JSONExporter(str(output_dir))
    exporter.export_single(item_data, "example_item")

    print(f"\n✓ Data exported to: {output_dir}/example_item.json")

    return 0


if __name__ == "__main__":
    sys.exit(main())

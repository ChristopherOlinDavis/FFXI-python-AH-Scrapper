#!/usr/bin/env python3
"""
Demo workflow - Shows the complete pipeline using saved HTML
This demonstrates what would happen in a live scrape
"""

import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from ffxi_ah_scraper.parsers.item_parser import ItemParser
from ffxi_ah_scraper.parsers.wiki_parser import WikiParser
from ffxi_ah_scraper.utils.wiki_comparator import WikiComparator
from loguru import logger


def demo_ffxiah_parsing():
    """Demo: Parse ffxiah.com HTML"""
    logger.info("=" * 70)
    logger.info("STEP 1: Parsing ffxiah.com Data")
    logger.info("=" * 70)

    html_file = Path("data/raw/warrior_die_5477.html")
    logger.info(f"Reading: {html_file}")

    with open(html_file, "r") as f:
        html = f.read()

    parser = ItemParser(html)
    item_data = parser.extract_item_data()

    logger.success(f"✓ Parsed: {item_data.get('item_name')}")
    logger.info(f"  Item ID: {item_data.get('item_id')}")
    logger.info(f"  Category: {item_data.get('category')}")
    logger.info(f"  Median Price: {item_data.get('stock_data', {}).get('median_price'):,} gil")
    logger.info(f"  Stock: {item_data.get('stock_data', {}).get('current_stock')}")

    # Show vendor prices
    vendors = item_data.get('vendor_prices', [])
    logger.info(f"  Vendor Prices: {len(vendors)} found")
    for v in vendors:
        logger.info(f"    - {v['npc_name']} ({v['zone']}): {v['price']:,} gil")

    # Show external links
    links = item_data.get('external_links', {})
    logger.info(f"  External Links: {len(links)} found")
    for name, url in links.items():
        logger.info(f"    - {name}: {url}")

    # Save to processed
    output_file = Path("data/processed/warrior_die_demo.json")
    with open(output_file, "w") as f:
        json.dump(item_data, f, indent=2, default=str)

    logger.info(f"📁 Saved to: {output_file}")
    logger.info("")

    return item_data


def demo_cost_report(item_data):
    """Demo: Generate cost analysis report"""
    logger.info("=" * 70)
    logger.info("STEP 2: Cost & Acquisition Analysis")
    logger.info("=" * 70)

    stock_data = item_data.get('stock_data', {})
    vendors = item_data.get('vendor_prices', [])

    # Market analysis
    logger.info("MARKET DATA:")
    logger.info(f"  Median Price: {stock_data.get('median_price', 0):,} gil")
    logger.info(f"  Price Range: {stock_data.get('min_price', 0):,} - {stock_data.get('max_price', 0):,} gil")
    logger.info(f"  Average: {stock_data.get('average_price', 0):,} gil")
    logger.info(f"  Last Sale: {stock_data.get('last_price', 0):,} gil")
    logger.info(f"  Sales Rate: {stock_data.get('sales_rate', 'Unknown')}")
    logger.info(f"  Sales/Day: {stock_data.get('sales_per_day', 0):.2f}")
    logger.info("")

    # Vendor comparison
    if vendors:
        logger.info("VENDOR OPTIONS:")
        cheapest_vendor = None
        cheapest_price = float('inf')

        for v in vendors:
            price = v.get('price', 0)
            logger.info(f"  {v['npc_name']} ({v['zone']}): {price:,} gil")
            if price < cheapest_price:
                cheapest_price = price
                cheapest_vendor = v

        if cheapest_vendor:
            logger.info("")
            logger.info(f"  💰 Cheapest Vendor: {cheapest_vendor['npc_name']} @ {cheapest_price:,} gil")
            median_price = stock_data.get('median_price', 0)
            if median_price > 0:
                savings = cheapest_price - median_price
                if savings < 0:
                    logger.info(f"  💸 Cheaper than AH median by: {abs(savings):,} gil")
                else:
                    logger.info(f"  ⚠️  More expensive than AH median by: {savings:,} gil")
    else:
        logger.info("VENDOR OPTIONS: None (not sold by NPCs)")

    logger.info("")

    # Price history
    price_data = item_data.get('price_data', [])
    if price_data:
        logger.info(f"RECENT SALES: {len(price_data)} transactions")
        logger.info("  Last 5 sales:")
        for sale in price_data[:5]:
            logger.info(f"    {sale['date']}: {sale['price']:,} gil ({sale['seller']} → {sale['buyer']})")

    logger.info("")


def demo_wiki_comparison():
    """Demo: What wiki comparison would look like"""
    logger.info("=" * 70)
    logger.info("STEP 3: Wiki Data Comparison (Demo)")
    logger.info("=" * 70)
    logger.info("NOTE: In a live scrape, this would:")
    logger.info("  1. Scrape BG Wiki for acquisition data")
    logger.info("  2. Scrape FFXIclopedia for acquisition data")
    logger.info("  3. Compare the two and log differences")
    logger.info("")

    # Create mock wiki data to demonstrate comparison
    logger.info("Creating mock wiki data for demonstration...")

    bg_wiki_data = {
        "wiki_source": "bg_wiki",
        "obtained_from": ["Dropped by monsters", "Quest reward"],
        "crafted_from": {
            "is_craftable": False,
        },
        "purchased_from": [
            {"npc_name": "Chayaya", "location": "Bearclaw Pinnacle", "price": "68000 gil"}
        ],
        "dropped_by": [
            {"info": "Dynamis - Beaucedine (Rare)"},
            {"info": "Limbus - Omega"},
        ],
        "quest_reward": [
            {"quest_name": "A Crystalline Prophecy Mission 3-1"}
        ],
    }

    ffxiclopedia_data = {
        "wiki_source": "ffxiclopedia",
        "obtained_from": ["Dropped by monsters", "Quest reward", "Special event"],
        "crafted_from": {
            "is_craftable": False,
        },
        "purchased_from": [
            {"npc_name": "Chayaya", "location": "Bearclaw Pinnacle", "price": "68000 gil"}
        ],
        "dropped_by": [
            {"info": "Dynamis - Beaucedine (Rare)"},
            {"info": "Einherjar"},  # Different from BG Wiki
        ],
        "quest_reward": [
            {"quest_name": "A Crystalline Prophecy Mission 3-1"}
        ],
    }

    # Compare them
    comparator = WikiComparator()
    comparison = comparator.compare_acquisition_data(bg_wiki_data, ffxiclopedia_data)

    # Show comparison results
    logger.info(f"Confidence Level: {comparison['confidence'].upper()}")
    logger.info(f"Differences Found: {len(comparison['differences_found'])}")
    logger.info("")

    if comparison['differences_found']:
        logger.warning("DIFFERENCES DETECTED:")
        for diff in comparison['differences_found']:
            logger.info(f"  Field: {diff['field']}")
            if 'only_in_bg_wiki' in diff and diff['only_in_bg_wiki']:
                logger.info(f"    Only in BG Wiki: {diff['only_in_bg_wiki']}")
            if 'only_in_ffxiclopedia' in diff and diff['only_in_ffxiclopedia']:
                logger.info(f"    Only in FFXIclopedia: {diff['only_in_ffxiclopedia']}")
        logger.info("")
        logger.info("💡 TIP: Review these differences to determine which source is correct")
    else:
        logger.success("✓ Perfect match! No differences found between wikis")

    logger.info("")

    # Save comparison report
    output_file = Path("data/processed/wiki_comparison_demo.json")
    with open(output_file, "w") as f:
        json.dump(comparison, f, indent=2, default=str)
    logger.info(f"📁 Comparison saved to: {output_file}")

    # Generate text report
    report = comparator.generate_comparison_report(comparison)
    report_file = Path("data/processed/wiki_comparison_report.txt")
    with open(report_file, "w") as f:
        f.write(report)
    logger.info(f"📁 Report saved to: {report_file}")

    logger.info("")


def show_file_structure():
    """Show where all files are saved"""
    logger.info("=" * 70)
    logger.info("FILE OUTPUT LOCATIONS")
    logger.info("=" * 70)

    logger.info("📂 data/")
    logger.info("  ├── raw/          (Raw HTML files)")
    for file in sorted(Path("data/raw").glob("*.html")):
        size = file.stat().st_size
        logger.info(f"  │   └── {file.name} ({size:,} bytes)")

    logger.info("  │")
    logger.info("  └── processed/    (Parsed JSON data)")
    for file in sorted(Path("data/processed").glob("*.json")):
        size = file.stat().st_size
        logger.info(f"      ├── {file.name} ({size:,} bytes)")

    for file in sorted(Path("data/processed").glob("*.txt")):
        size = file.stat().st_size
        logger.info(f"      └── {file.name} ({size:,} bytes)")

    logger.info("")


def main():
    logger.info("")
    logger.info("🎮 FFXI ITEM ACQUISITION & COST ANALYSIS - DEMO")
    logger.info("")

    # Step 1: Parse ffxiah data
    item_data = demo_ffxiah_parsing()

    # Step 2: Cost analysis
    demo_cost_report(item_data)

    # Step 3: Wiki comparison demo
    demo_wiki_comparison()

    # Show file structure
    show_file_structure()

    logger.info("=" * 70)
    logger.info("✅ DEMO COMPLETE")
    logger.info("=" * 70)
    logger.info("")
    logger.info("In a live environment, the workflow would be:")
    logger.info("  1. Scrape ffxiah.com → data/raw/*.html + data/processed/*.json")
    logger.info("  2. Extract wiki URLs from ffxiah data")
    logger.info("  3. Scrape BG Wiki → data/raw/*_bg_wiki.html + data/processed/*_bg_wiki.json")
    logger.info("  4. Scrape FFXIclopedia → data/raw/*_ffxiclopedia.html + data/processed/*_ffxiclopedia.json")
    logger.info("  5. Compare wiki data → data/processed/*_comparison.json")
    logger.info("  6. Generate final report with cost analysis")
    logger.info("")
    logger.info("All files are saved in data/ directory for review and reuse!")
    logger.info("")

    return 0


if __name__ == "__main__":
    sys.exit(main())

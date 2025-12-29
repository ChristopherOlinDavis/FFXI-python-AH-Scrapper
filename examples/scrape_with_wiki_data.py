#!/usr/bin/env python3
"""
Example: Scrape item data with wiki acquisition information

This example demonstrates:
1. Scraping ffxiah.com for price and market data
2. Extracting vendor prices and external wiki links
3. Scraping both BG Wiki and FFXIclopedia for acquisition data
4. Comparing the wiki data and logging differences
5. Generating a comprehensive item report with cost analysis
"""

import sys
import json
from pathlib import Path

# Add parent src directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from ffxi_ah_scraper.scrapers.playwright_scraper import PlaywrightScraper
from ffxi_ah_scraper.parsers.item_parser import ItemParser
from ffxi_ah_scraper.parsers.wiki_parser import WikiParser
from ffxi_ah_scraper.utils.wiki_comparator import WikiComparator
from ffxi_ah_scraper.utils.config_loader import load_config
from loguru import logger


def scrape_item_with_acquisition_data(item_url: str, config: dict) -> dict:
    """
    Scrape complete item data including wiki acquisition information

    Args:
        item_url: URL of the item on ffxiah.com
        config: Configuration dictionary

    Returns:
        Complete item data with acquisition info
    """
    item_data = {}

    logger.info(f"Starting comprehensive scrape for: {item_url}")

    # Step 1: Scrape ffxiah.com for market data
    logger.info("Step 1: Scraping market data from ffxiah.com...")
    with PlaywrightScraper(config) as scraper:
        html = scraper.scrape_with_retry(item_url)

        if not html:
            logger.error("Failed to scrape item page")
            return {}

        parser = ItemParser(html)
        item_data = parser.extract_item_data()

    logger.success(
        f"✓ Scraped market data for: {item_data.get('item_name', 'Unknown')}"
    )

    # Step 2: Check for external wiki links
    external_links = item_data.get("external_links", {})

    if not external_links:
        logger.warning("No external wiki links found - skipping wiki scraping")
        return item_data

    logger.info("Step 2: Scraping acquisition data from wikis...")

    # Step 3: Scrape BG Wiki if available
    bg_wiki_data = {}
    if "bg_wiki" in external_links:
        logger.info(f"  - Scraping BG Wiki: {external_links['bg_wiki']}")
        with PlaywrightScraper(config) as scraper:
            wiki_html = scraper.scrape_with_retry(external_links["bg_wiki"])

            if wiki_html:
                wiki_parser = WikiParser(wiki_html, wiki_type="bg_wiki")
                bg_wiki_data = wiki_parser.extract_acquisition_data()
                logger.success("  ✓ BG Wiki data extracted")
            else:
                logger.warning("  ✗ Failed to scrape BG Wiki")

    # Step 4: Scrape FFXIclopedia if available
    ffxiclopedia_data = {}
    if "ffxiclopedia" in external_links:
        logger.info(f"  - Scraping FFXIclopedia: {external_links['ffxiclopedia']}")
        with PlaywrightScraper(config) as scraper:
            wiki_html = scraper.scrape_with_retry(external_links["ffxiclopedia"])

            if wiki_html:
                wiki_parser = WikiParser(wiki_html, wiki_type="ffxiclopedia")
                ffxiclopedia_data = wiki_parser.extract_acquisition_data()
                logger.success("  ✓ FFXIclopedia data extracted")
            else:
                logger.warning("  ✗ Failed to scrape FFXIclopedia")

    # Step 5: Compare wiki data if we have both
    if bg_wiki_data and ffxiclopedia_data:
        logger.info("Step 3: Comparing wiki data...")
        comparator = WikiComparator()
        comparison = comparator.compare_acquisition_data(
            bg_wiki_data, ffxiclopedia_data
        )

        # Generate and log comparison report
        report = comparator.generate_comparison_report(comparison)
        logger.info(f"\n{report}")

        # Use merged data
        item_data["acquisition_data"] = comparison["merged_data"]
        item_data["wiki_comparison"] = {
            "differences_found": len(comparison["differences_found"]),
            "confidence": comparison["confidence"],
            "details": comparison["differences_found"],
        }
    elif bg_wiki_data:
        logger.info("Using BG Wiki data only")
        item_data["acquisition_data"] = bg_wiki_data
    elif ffxiclopedia_data:
        logger.info("Using FFXIclopedia data only")
        item_data["acquisition_data"] = ffxiclopedia_data

    return item_data


def generate_cost_report(item_data: dict) -> str:
    """
    Generate a cost and acquisition report

    Args:
        item_data: Complete item data

    Returns:
        Formatted report string
    """
    lines = [
        "",
        "=" * 70,
        f"ITEM ACQUISITION & COST REPORT: {item_data.get('item_name', 'Unknown')}",
        "=" * 70,
        "",
    ]

    # Market data
    stock_data = item_data.get("stock_data", {})
    lines.append("MARKET DATA (ffxiah.com)")
    lines.append("-" * 70)
    lines.append(f"  Median Price: {stock_data.get('median_price', 0):,} gil")
    lines.append(
        f"  Price Range: {stock_data.get('min_price', 0):,} - {stock_data.get('max_price', 0):,} gil"
    )
    lines.append(f"  Current Stock: {stock_data.get('current_stock', 0)}")
    lines.append(f"  Sales Rate: {stock_data.get('sales_rate', 'Unknown')}")
    lines.append(
        f"  Sales/Day: {stock_data.get('sales_per_day', 0):.2f} transactions"
    )
    lines.append("")

    # Vendor prices
    vendor_prices = item_data.get("vendor_prices", [])
    if vendor_prices:
        lines.append("VENDOR PRICES")
        lines.append("-" * 70)
        for vendor in vendor_prices:
            lines.append(
                f"  {vendor.get('npc_name', 'Unknown')} "
                f"({vendor.get('zone', 'Unknown')}): "
                f"{vendor.get('price', 0):,} gil"
            )
        lines.append("")

    # Acquisition methods
    acquisition = item_data.get("acquisition_data", {})
    if acquisition:
        lines.append("ACQUISITION METHODS")
        lines.append("-" * 70)

        # Crafting
        crafted_from = acquisition.get("crafted_from", {})
        if crafted_from.get("is_craftable"):
            lines.append(f"  Craftable: YES")
            lines.append(f"    Craft Type: {crafted_from.get('craft_type', 'Unknown')}")
            lines.append(
                f"    Skill Level: {crafted_from.get('skill_level', 'Unknown')}"
            )
            materials = crafted_from.get("materials", [])
            if materials:
                lines.append(f"    Materials:")
                for mat in materials:
                    lines.append(f"      - {mat}")
        else:
            lines.append("  Craftable: NO")

        lines.append("")

        # Dropped by
        dropped_by = acquisition.get("dropped_by", [])
        if dropped_by:
            lines.append(f"  Dropped By: ({len(dropped_by)} sources)")
            for drop in dropped_by[:5]:  # Show first 5
                if "monster" in drop:
                    lines.append(
                        f"    - {drop.get('monster')} "
                        f"({drop.get('location', 'Unknown')}) "
                        f"[{drop.get('rate', 'Unknown rate')}]"
                    )
                else:
                    lines.append(f"    - {drop.get('info', 'Unknown')}")
            if len(dropped_by) > 5:
                lines.append(f"    ... and {len(dropped_by) - 5} more")
            lines.append("")

        # Purchased from
        purchased_from = acquisition.get("purchased_from", [])
        if purchased_from:
            lines.append(f"  Purchased From:")
            for vendor in purchased_from[:5]:
                if "npc_name" in vendor:
                    lines.append(
                        f"    - {vendor.get('npc_name')} "
                        f"({vendor.get('location', 'Unknown')}) "
                        f"- {vendor.get('price', 'Unknown price')}"
                    )
                else:
                    lines.append(f"    - {vendor.get('info', 'Unknown')}")
            lines.append("")

        # Quests
        quests = acquisition.get("quest_reward", [])
        if quests:
            lines.append(f"  Quest Rewards:")
            for quest in quests[:5]:
                lines.append(f"    - {quest.get('quest_name', 'Unknown quest')}")
            lines.append("")

    # Wiki comparison
    wiki_comp = item_data.get("wiki_comparison", {})
    if wiki_comp:
        lines.append("WIKI DATA COMPARISON")
        lines.append("-" * 70)
        lines.append(f"  Differences Found: {wiki_comp.get('differences_found', 0)}")
        lines.append(f"  Data Confidence: {wiki_comp.get('confidence', 'Unknown').upper()}")
        lines.append("")

    lines.append("=" * 70)

    return "\n".join(lines)


def main():
    """Main execution"""
    # Load configuration
    config = load_config("config.yaml")

    # Example item URL
    item_url = "https://www.ffxiah.com/item/5477/warrior-die"

    logger.info("=" * 70)
    logger.info("FFXI Item Acquisition & Cost Analysis")
    logger.info("=" * 70)
    logger.info("")

    # Scrape comprehensive data
    item_data = scrape_item_with_acquisition_data(item_url, config)

    if not item_data:
        logger.error("Failed to scrape item data")
        return 1

    # Generate and display cost report
    report = generate_cost_report(item_data)
    print(report)

    # Save to file
    output_dir = Path(__file__).parent.parent / "data/processed"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "warrior_die_full_analysis.json"
    with open(output_file, "w") as f:
        json.dump(item_data, f, indent=2, default=str)

    logger.success(f"✓ Complete analysis saved to: {output_file}")

    return 0


if __name__ == "__main__":
    sys.exit(main())

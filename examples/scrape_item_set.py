#!/usr/bin/env python3
"""
Scrape complete item sets with acquisition data

This script scrapes entire categories (like WHM spells) and generates
comprehensive JSON with all acquisition methods for each item.

Usage:
    python scrape_item_set.py whm_spells
    python scrape_item_set.py --category "white-magic"
    python scrape_item_set.py --url "https://www.ffxiah.com/browse/28/white-magic"
"""

import argparse
import json
import sys
from pathlib import Path
from time import sleep
from typing import Dict, List

from loguru import logger

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from ffxi_ah_scraper.analyzers.cost_analyzer import CostAnalyzer
from ffxi_ah_scraper.database.connection import get_session
from ffxi_ah_scraper.scrapers.ffxiah_scraper import FFXIAHScraper


def load_item_set(set_name: str) -> List[Dict]:
    """Load item set from file"""
    set_file = Path(__file__).parent.parent / "data" / "item_sets" / f"{set_name}.txt"

    if not set_file.exists():
        logger.error(f"Item set not found: {set_file}")
        return []

    items = []
    with open(set_file) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue

            parts = line.split(",")
            if len(parts) >= 2:
                items.append(
                    {
                        "item_id": int(parts[0]),
                        "item_name": parts[1],
                        "metadata": parts[2] if len(parts) > 2 else None,
                    }
                )

    logger.info(f"Loaded {len(items)} items from {set_name}")
    return items


def scrape_category_browse(url: str, server: str = "Asura") -> List[Dict]:
    """
    Scrape an entire category from ffxiah browse page

    Args:
        url: ffxiah.com browse URL (e.g., /browse/28/white-magic)
        server: Server name

    Returns:
        List of items found in category
    """
    logger.info(f"Scraping category: {url}")

    scraper = FFXIAHScraper()
    # TODO: Implement category scraping
    # This would parse the browse page and extract all item IDs

    logger.warning("Category scraping not yet implemented")
    logger.info("For now, create an item set file manually")
    return []


def analyze_item_set(
    items: List[Dict], server: str = "Asura", output_file: str = None
) -> List[Dict]:
    """
    Analyze entire item set and generate comprehensive report

    Args:
        items: List of items to analyze
        server: Server name
        output_file: Optional JSON output file

    Returns:
        List of items with full acquisition data
    """
    session = get_session()
    analyzer = CostAnalyzer(session)

    results = []

    logger.info(f"Analyzing {len(items)} items on {server}...")

    for idx, item in enumerate(items, 1):
        item_id = item["item_id"]
        item_name = item["item_name"]

        logger.info(f"[{idx}/{len(items)}] Analyzing: {item_name}")

        try:
            # Get all acquisition costs
            costs = analyzer.analyze_all_costs(item_id, server)

            # Build comprehensive record
            record = {
                "item_id": item_id,
                "item_name": item_name,
                "metadata": item.get("metadata"),
                "server": server,
                "acquisition_methods": {},
                "best_method": None,
                "best_price": None,
            }

            # Add auction house data
            if costs.get("auction_house"):
                ah = costs["auction_house"]
                record["acquisition_methods"]["auction_house"] = {
                    "price": ah.get("median_price"),
                    "stock": ah.get("current_stock"),
                    "velocity": ah.get("sales_per_day"),
                    "last_updated": str(ah.get("last_updated")),
                }

            # Add vendor data
            if costs.get("vendor"):
                vendors = costs["vendor"]
                record["acquisition_methods"]["vendors"] = [
                    {
                        "npc": v.get("npc_name"),
                        "zone": v.get("zone"),
                        "price": v.get("price"),
                    }
                    for v in (vendors if isinstance(vendors, list) else [vendors])
                ]

            # Add crafting data
            if costs.get("crafting"):
                craft = costs["crafting"]
                record["acquisition_methods"]["crafting"] = {
                    "craft_type": craft.get("craft_type"),
                    "skill_level": craft.get("skill_level"),
                    "material_cost": craft.get("material_cost"),
                    "crystal_cost": craft.get("crystal_cost"),
                    "total_cost": craft.get("total_cost"),
                }

            # Add farming data
            if costs.get("farming"):
                farms = costs["farming"]
                record["acquisition_methods"]["farming"] = [
                    {
                        "zone": f.get("zone"),
                        "mob": f.get("mob_name"),
                        "drop_rate": f.get("drop_rate"),
                    }
                    for f in (farms if isinstance(farms, list) else [farms])
                ]

            # Add quest data
            if costs.get("quests"):
                quests = costs["quests"]
                record["acquisition_methods"]["quests"] = [
                    {
                        "quest": q.get("quest_name"),
                        "zone": q.get("zone"),
                        "reward_type": q.get("reward_type"),
                    }
                    for q in (quests if isinstance(quests, list) else [quests])
                ]

            # Determine best method
            best = costs.get("best_method")
            if best:
                record["best_method"] = best.get("method")
                record["best_price"] = best.get("cost")
                record["recommendation"] = best.get("recommendation")

            results.append(record)

            # Rate limiting
            sleep(1)

        except Exception as e:
            logger.error(f"Error analyzing {item_name}: {e}")
            continue

    # Save to file
    if output_file:
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, "w") as f:
            json.dump(results, f, indent=2, default=str)

        logger.success(f"Saved results to: {output_path}")

    session.close()
    return results


def print_summary(results: List[Dict]):
    """Print summary of acquisition analysis"""

    logger.info("=" * 80)
    logger.info(f"ITEM SET ANALYSIS SUMMARY ({len(results)} items)")
    logger.info("=" * 80)

    # Count by best method
    method_counts = {}
    for item in results:
        method = item.get("best_method", "unknown")
        method_counts[method] = method_counts.get(method, 0) + 1

    logger.info("\nBest Acquisition Methods:")
    for method, count in sorted(
        method_counts.items(), key=lambda x: x[1], reverse=True
    ):
        logger.info(f"  {method:20s}: {count:3d} items")

    # Show price range
    prices = [
        item["best_price"] for item in results if item.get("best_price") is not None
    ]
    if prices:
        logger.info(f"\nPrice Range:")
        logger.info(f"  Min: {min(prices):,} gil")
        logger.info(f"  Max: {max(prices):,} gil")
        logger.info(f"  Avg: {sum(prices) // len(prices):,} gil")
        logger.info(f"  Total (if buying all): {sum(prices):,} gil")

    # Show sample items
    logger.info("\nSample Items:")
    for item in results[:5]:
        logger.info(f"\n  {item['item_name']}:")
        logger.info(f"    Best: {item['best_method']} @ {item['best_price']:,} gil")
        if item.get("recommendation"):
            logger.info(f"    Note: {item['recommendation']}")

    logger.info("\n" + "=" * 80)


def main():
    parser = argparse.ArgumentParser(
        description="Scrape and analyze item sets with acquisition data"
    )
    parser.add_argument(
        "set_name", nargs="?", help="Item set name (e.g., whm_spells, cor_dice)"
    )
    parser.add_argument(
        "--category", help="ffxiah category name (e.g., white-magic)"
    )
    parser.add_argument("--url", help="ffxiah browse URL")
    parser.add_argument(
        "--server", default="Asura", help="Server name (default: Asura)"
    )
    parser.add_argument(
        "--output",
        help="Output JSON file (default: data/processed/{set_name}_acquisition.json)",
    )

    args = parser.parse_args()

    # Determine items to scrape
    items = []

    if args.set_name:
        # Load from item set file
        items = load_item_set(args.set_name)
        output_file = (
            args.output
            or f"data/processed/{args.set_name}_acquisition.json"
        )

    elif args.category or args.url:
        # Scrape from category
        url = args.url or f"https://www.ffxiah.com/browse/{args.category}"
        items = scrape_category_browse(url, args.server)
        output_file = (
            args.output
            or f"data/processed/{args.category}_acquisition.json"
        )
    else:
        parser.print_help()
        return

    if not items:
        logger.error("No items to analyze")
        return

    # Analyze all items
    results = analyze_item_set(items, args.server, output_file)

    # Print summary
    print_summary(results)

    logger.info("\n✅ Complete! Use this JSON in your app table.")


if __name__ == "__main__":
    main()

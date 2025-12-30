#!/usr/bin/env python3
"""
Build curated item sets from ffxiah browse categories

This scrapes ffxiah's category pages and auto-generates organized
item set files for easy batch processing.

Usage:
    python build_item_sets.py --all              # Scrape all categories
    python build_item_sets.py --category 28      # White Magic only
    python build_item_sets.py --popular          # Most useful sets only
"""

import argparse
import json
import re
from pathlib import Path
from time import sleep
from typing import Dict, List, Optional

from bs4 import BeautifulSoup
from loguru import logger

# Category mapping from ffxiah.com/browse
FFXIAH_CATEGORIES = {
    # Magic
    "white_magic": {"id": 28, "name": "White Magic", "type": "spell"},
    "black_magic": {"id": 27, "name": "Black Magic", "type": "spell"},
    "red_magic": {"id": 29, "name": "Red Magic", "type": "spell"},
    "blue_magic": {"id": 26, "name": "Blue Magic", "type": "spell"},
    "bard_songs": {"id": 34, "name": "Bard Songs", "type": "spell"},
    "ninjutsu": {"id": 33, "name": "Ninjutsu", "type": "spell"},
    "summoning": {"id": 32, "name": "Summoning", "type": "spell"},
    "geomancy": {"id": 77, "name": "Geomancy", "type": "spell"},
    "trust_magic": {"id": 78, "name": "Trust Magic", "type": "spell"},

    # Job Tools
    "ninja_tools": {"id": 36, "name": "Ninja Tools", "type": "consumable"},
    "ninja_tools_sushi": {"id": 22, "name": "Sushi (NIN)", "type": "consumable"},
    "universal_tools": {"id": 35, "name": "Universal Tools", "type": "consumable"},

    # Consumables
    "medicines": {"id": 44, "name": "Medicines", "type": "consumable"},
    "food_meals": {"id": 54, "name": "Food & Meals", "type": "consumable"},
    "fish_sushi": {"id": 22, "name": "Sushi", "type": "consumable"},
    "sweets": {"id": 23, "name": "Sweets", "type": "consumable"},
    "drinks": {"id": 24, "name": "Drinks", "type": "consumable"},

    # Crafting
    "crystals": {"id": 56, "name": "Crystals", "type": "material"},
    "ingredients": {"id": 57, "name": "Ingredients", "type": "material"},
    "fish": {"id": 58, "name": "Fish", "type": "material"},
    "meat_eggs": {"id": 59, "name": "Meat & Eggs", "type": "material"},
    "vegetables": {"id": 60, "name": "Vegetables", "type": "material"},
    "fruit_seeds": {"id": 61, "name": "Fruit & Seeds", "type": "material"},
    "seafood": {"id": 62, "name": "Seafood", "type": "material"},
    "seasonings": {"id": 63, "name": "Seasonings", "type": "material"},

    # Currency & Special
    "currency": {"id": 49, "name": "Currency", "type": "special"},
    "cards": {"id": 50, "name": "Cards", "type": "special"},
    "furnishings": {"id": 51, "name": "Furnishings", "type": "special"},
    "crystals_clusters": {"id": 56, "name": "Crystals & Clusters", "type": "material"},
}

# Popular sets to generate
POPULAR_SETS = [
    "white_magic",
    "black_magic",
    "red_magic",
    "ninja_tools",
    "medicines",
    "food_meals",
    "crystals",
]


def scrape_category_items(category_id: int, category_name: str) -> List[Dict]:
    """
    Scrape all items from an ffxiah category

    Args:
        category_id: ffxiah category ID
        category_name: Human-readable category name

    Returns:
        List of items with ID, name, and metadata
    """
    from playwright.sync_api import sync_playwright

    logger.info(f"Scraping category: {category_name} (ID: {category_id})")

    items = []
    base_url = f"https://www.ffxiah.com/browse/{category_id}"

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"
        )
        page = context.new_page()

        try:
            # Load first page
            logger.info(f"Loading {base_url}")
            page.goto(base_url, wait_until="domcontentloaded", timeout=30000)
            sleep(2)

            # Get HTML
            html = page.content()
            soup = BeautifulSoup(html, "html.parser")

            # Parse item table
            # ffxiah uses a table with class "stdlist" for browse results
            table = soup.find("table", class_="stdlist")

            if not table:
                logger.warning(f"No item table found for category {category_id}")
                return items

            rows = table.find("tbody").find_all("tr") if table.find("tbody") else []

            for row in rows:
                try:
                    # Extract item link
                    link = row.find("a", href=re.compile(r"/item/\d+"))
                    if not link:
                        continue

                    # Extract item ID from URL
                    match = re.search(r"/item/(\d+)", link["href"])
                    if not match:
                        continue

                    item_id = int(match.group(1))
                    item_name = link.text.strip()

                    # Extract additional metadata (level, jobs, etc.)
                    metadata = {}

                    # Try to get level requirement
                    level_cell = row.find("td", class_="level")
                    if level_cell:
                        metadata["level"] = level_cell.text.strip()

                    # Try to get jobs
                    jobs_cell = row.find("td", class_="jobs")
                    if jobs_cell:
                        metadata["jobs"] = jobs_cell.text.strip()

                    items.append({
                        "item_id": item_id,
                        "item_name": item_name,
                        "category": category_name,
                        "metadata": metadata,
                    })

                    logger.debug(f"  Found: {item_name} (ID: {item_id})")

                except Exception as e:
                    logger.warning(f"Error parsing row: {e}")
                    continue

            # TODO: Handle pagination for categories with >100 items
            # ffxiah shows pagination at bottom of page

            logger.success(f"Found {len(items)} items in {category_name}")

        except Exception as e:
            logger.error(f"Error scraping category {category_id}: {e}")

        finally:
            browser.close()

    return items


def save_item_set(items: List[Dict], set_name: str, output_dir: Path):
    """
    Save item set to file

    Args:
        items: List of items
        set_name: Set name (e.g., "whm_spells")
        output_dir: Output directory
    """
    output_file = output_dir / f"{set_name}.txt"
    output_dir.mkdir(parents=True, exist_ok=True)

    with open(output_file, "w") as f:
        # Write header
        f.write(f"# {items[0]['category'] if items else set_name}\n")
        f.write(f"# Auto-generated from ffxiah.com\n")
        f.write(f"# Total items: {len(items)}\n")
        f.write(f"# Format: item_id,item_name,metadata\n")
        f.write("#\n")

        # Write items
        for item in items:
            metadata_str = ""
            if item.get("metadata"):
                # Convert metadata dict to simple string
                meta = item["metadata"]
                if meta.get("level"):
                    metadata_str = f"level_{meta['level']}"
                elif meta.get("jobs"):
                    metadata_str = meta["jobs"][:20]  # Truncate long job lists

            line = f"{item['item_id']},{item['item_name']}"
            if metadata_str:
                line += f",{metadata_str}"
            f.write(line + "\n")

    logger.success(f"Saved {len(items)} items to {output_file}")

    # Also save JSON version
    json_file = output_dir / f"{set_name}.json"
    with open(json_file, "w") as f:
        json.dump(items, f, indent=2)

    logger.info(f"Also saved JSON to {json_file}")


def build_all_sets(categories: Dict, output_dir: Path):
    """Build all item sets"""

    for set_name, cat_info in categories.items():
        logger.info(f"\n{'=' * 80}")
        logger.info(f"Building: {cat_info['name']}")
        logger.info(f"{'=' * 80}")

        try:
            items = scrape_category_items(cat_info["id"], cat_info["name"])

            if items:
                save_item_set(items, set_name, output_dir)
            else:
                logger.warning(f"No items found for {set_name}")

            # Rate limiting
            sleep(3)

        except Exception as e:
            logger.error(f"Failed to build {set_name}: {e}")
            continue


def main():
    parser = argparse.ArgumentParser(
        description="Build curated item sets from ffxiah categories"
    )
    parser.add_argument(
        "--all", action="store_true", help="Build all category sets"
    )
    parser.add_argument(
        "--popular", action="store_true", help="Build only popular sets"
    )
    parser.add_argument(
        "--category", type=str, help="Build specific category (e.g., white_magic)"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="data/item_sets",
        help="Output directory (default: data/item_sets)",
    )

    args = parser.parse_args()
    output_dir = Path(args.output)

    if args.all:
        # Build all categories
        build_all_sets(FFXIAH_CATEGORIES, output_dir)

    elif args.popular:
        # Build only popular sets
        popular = {k: FFXIAH_CATEGORIES[k] for k in POPULAR_SETS}
        build_all_sets(popular, output_dir)

    elif args.category:
        # Build specific category
        if args.category not in FFXIAH_CATEGORIES:
            logger.error(f"Unknown category: {args.category}")
            logger.info(f"Available: {', '.join(FFXIAH_CATEGORIES.keys())}")
            return

        cat_info = FFXIAH_CATEGORIES[args.category]
        items = scrape_category_items(cat_info["id"], cat_info["name"])

        if items:
            save_item_set(items, args.category, output_dir)

    else:
        parser.print_help()
        return

    logger.info("\n" + "=" * 80)
    logger.success("✅ Item sets built successfully!")
    logger.info(f"Location: {output_dir}")
    logger.info("\nNext steps:")
    logger.info("  1. Review the generated .txt files")
    logger.info("  2. Run: python examples/scrape_item_set.py <set_name>")
    logger.info("  3. Import the JSON into your app")
    logger.info("=" * 80)


if __name__ == "__main__":
    main()

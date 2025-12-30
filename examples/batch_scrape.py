#!/usr/bin/env python3
"""
Example: Batch scrape multiple items

This script demonstrates batch scraping of multiple items from a list.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from loguru import logger

from ffxi_ah_scraper.batch import BatchConfig, BatchScraper


def main():
    """Batch scrape items"""
    # Configure batch scraping
    config = BatchConfig(
        delay_between_items=5.0,  # 5 seconds between items
        delay_between_sources=2.0,  # 2 seconds between sources
        scrape_ffxiah=True,
        scrape_bg_wiki=True,
        scrape_ffxiclopedia=False,  # Disabled due to bot protection
        save_html=True,
        save_json=True,
        skip_existing=True,  # Skip already scraped items
        stop_on_error=False,  # Continue even if one item fails
    )

    # Create scraper
    scraper = BatchScraper(config)

    # Option 1: Scrape from list
    items = [
        {"item_id": 5477, "name": "Warrior Die"},
        {"item_id": 5478, "name": "Monk Die"},
        {"item_id": 5479, "name": "White Mage Die"},
        {"item_id": 5480, "name": "Black Mage Die"},
        {"item_id": 5481, "name": "Red Mage Die"},
    ]

    logger.info("Starting batch scrape of dice items...")
    results = scraper.scrape_items(items)

    # Option 2: Scrape from file
    # items_file = Path(__file__).parent / "item_list.txt"
    # results = scraper.scrape_from_file(items_file)

    # Print results
    logger.success(f"\n✅ Batch scrape complete!")
    logger.info(f"Success rate: {scraper.get_success_rate():.1f}%")


if __name__ == "__main__":
    main()

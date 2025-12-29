#!/usr/bin/env python3
"""
Live scraping test - Small scale
Tests actual web scraping with file output tracking
"""

import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from ffxi_ah_scraper.scrapers.playwright_scraper import PlaywrightScraper
from ffxi_ah_scraper.parsers.item_parser import ItemParser
from ffxi_ah_scraper.parsers.wiki_parser import WikiParser
from ffxi_ah_scraper.utils.config_loader import load_config
from loguru import logger


def test_ffxiah_scrape(config):
    """Test scraping ffxiah.com"""
    logger.info("=" * 70)
    logger.info("TEST 1: Scraping ffxiah.com")
    logger.info("=" * 70)

    item_url = "https://www.ffxiah.com/item/5477/warrior-die"
    logger.info(f"Target: {item_url}")

    with PlaywrightScraper(config) as scraper:
        logger.info("Fetching page...")
        html = scraper.scrape_with_retry(item_url)

        if not html:
            logger.error("❌ Failed to fetch page")
            return None

        logger.success(f"✓ Fetched {len(html):,} bytes of HTML")

        # Save raw HTML
        raw_file = Path("data/raw/warrior_die_live_test.html")
        raw_file.parent.mkdir(parents=True, exist_ok=True)
        with open(raw_file, "w", encoding="utf-8") as f:
            f.write(html)
        logger.info(f"📁 Saved raw HTML: {raw_file}")

        # Parse it
        logger.info("Parsing data...")
        parser = ItemParser(html)
        item_data = parser.extract_item_data()

        if item_data:
            logger.success(f"✓ Parsed: {item_data.get('item_name')}")
            logger.info(f"  Item ID: {item_data.get('item_id')}")
            logger.info(f"  Median Price: {item_data.get('stock_data', {}).get('median_price'):,} gil")
            logger.info(f"  Vendor Prices: {len(item_data.get('vendor_prices', []))} found")
            logger.info(f"  External Links: {len(item_data.get('external_links', {}))} found")

            # Save parsed data
            output_file = Path("data/processed/warrior_die_live_test.json")
            output_file.parent.mkdir(parents=True, exist_ok=True)
            with open(output_file, "w") as f:
                json.dump(item_data, f, indent=2, default=str)
            logger.info(f"📁 Saved parsed data: {output_file}")

            return item_data
        else:
            logger.error("❌ Failed to parse data")
            return None


def test_wiki_scrape(wiki_url, wiki_type, config):
    """Test scraping a wiki page"""
    logger.info("")
    logger.info("=" * 70)
    logger.info(f"TEST 2: Scraping {wiki_type.upper()}")
    logger.info("=" * 70)
    logger.info(f"Target: {wiki_url}")

    with PlaywrightScraper(config) as scraper:
        logger.info("Fetching wiki page...")
        try:
            html = scraper.scrape_with_retry(wiki_url)

            if not html:
                logger.warning(f"❌ Failed to fetch {wiki_type} (may have bot protection)")
                return None

            logger.success(f"✓ Fetched {len(html):,} bytes of HTML")

            # Save raw HTML
            raw_file = Path(f"data/raw/warrior_die_{wiki_type}_test.html")
            with open(raw_file, "w", encoding="utf-8") as f:
                f.write(html)
            logger.info(f"📁 Saved raw HTML: {raw_file}")

            # Parse it
            logger.info("Parsing wiki data...")
            parser = WikiParser(html, wiki_type=wiki_type)
            wiki_data = parser.extract_acquisition_data()

            # Save parsed data
            output_file = Path(f"data/processed/warrior_die_{wiki_type}_test.json")
            with open(output_file, "w") as f:
                json.dump(wiki_data, f, indent=2, default=str)
            logger.info(f"📁 Saved parsed data: {output_file}")

            # Show what we found
            logger.info("Extracted data summary:")
            logger.info(f"  Obtained from: {len(wiki_data.get('obtained_from', []))} methods")
            logger.info(f"  Craftable: {wiki_data.get('crafted_from', {}).get('is_craftable', False)}")
            logger.info(f"  Vendors: {len(wiki_data.get('purchased_from', []))}")
            logger.info(f"  Dropped by: {len(wiki_data.get('dropped_by', []))}")
            logger.info(f"  Quest rewards: {len(wiki_data.get('quest_reward', []))}")

            return wiki_data

        except Exception as e:
            logger.error(f"❌ Error scraping {wiki_type}: {str(e)}")
            return None


def main():
    config = load_config("config.yaml")

    logger.info("🚀 Starting Live Scraping Test")
    logger.info("")

    # Test 1: Scrape ffxiah.com
    item_data = test_ffxiah_scrape(config)

    if not item_data:
        logger.error("Cannot continue without item data")
        return 1

    # Get wiki links from item data
    external_links = item_data.get("external_links", {})

    if not external_links:
        logger.warning("No external wiki links found")
        return 1

    # Test 2: Try BG Wiki
    if "bg_wiki" in external_links:
        bg_wiki_data = test_wiki_scrape(
            external_links["bg_wiki"],
            "bg_wiki",
            config
        )

    # Test 3: Try FFXIclopedia
    if "ffxiclopedia" in external_links:
        ffxi_data = test_wiki_scrape(
            external_links["ffxiclopedia"],
            "ffxiclopedia",
            config
        )

    # Summary
    logger.info("")
    logger.info("=" * 70)
    logger.info("TEST SUMMARY")
    logger.info("=" * 70)
    logger.info(f"Files saved in:")
    logger.info(f"  Raw HTML: data/raw/")
    logger.info(f"  Parsed JSON: data/processed/")

    # List all files
    logger.info("")
    logger.info("Output files:")
    for file in sorted(Path("data").rglob("*_test.*")):
        size = file.stat().st_size
        logger.info(f"  📄 {file} ({size:,} bytes)")

    logger.info("")
    logger.info("✅ Test complete!")

    return 0


if __name__ == "__main__":
    sys.exit(main())

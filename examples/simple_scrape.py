#!/usr/bin/env python3
"""
Simple example of using the FFXI AH Scraper

This example demonstrates basic usage of the scraper to fetch
and parse item data from FFXI Auction House.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from ffxi_ah_scraper.scrapers.playwright_scraper import PlaywrightScraper
from ffxi_ah_scraper.parsers.item_parser import ItemParser
from ffxi_ah_scraper.exporters.json_exporter import JSONExporter
from ffxi_ah_scraper.utils.config_loader import load_config
from ffxi_ah_scraper.utils.logger_setup import setup_logger
from loguru import logger


def main():
    """Main example function"""
    # Load configuration
    config_path = Path(__file__).parent.parent / "config.yaml"
    config = load_config(str(config_path))

    # Setup logging
    setup_logger(config)

    logger.info("Starting simple scrape example")

    # Initialize scraper with context manager
    with PlaywrightScraper(config) as scraper:
        # Example URL - UPDATE THIS with actual FFXI AH URL
        example_url = "https://www.ffxiah.com/item/4096"

        logger.info(f"Scraping: {example_url}")

        # Scrape the page
        html = scraper.scrape_with_retry(example_url)

        if html:
            # Parse the HTML
            parser = ItemParser(html)
            item_data = parser.extract_item_data()

            # Print the results
            logger.info("Extracted item data:")
            for key, value in item_data.items():
                logger.info(f"  {key}: {value}")

            # Export to JSON
            exporter = JSONExporter("data/processed")
            exporter.export_single(item_data, "example_item")

            logger.success("Example complete! Check data/processed/example_item.json")
        else:
            logger.error("Failed to scrape the page")


if __name__ == "__main__":
    main()

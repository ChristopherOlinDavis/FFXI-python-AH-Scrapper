#!/usr/bin/env python3
"""
FFXI Auction House Scraper - Main Entry Point

This script demonstrates how to use the FFXI AH scraper to collect
item data and export it for price comparison.
"""

import sys
from pathlib import Path
from typing import List, Dict, Any

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from ffxi_ah_scraper.scrapers.playwright_scraper import PlaywrightScraper
from ffxi_ah_scraper.scrapers.selenium_scraper import SeleniumScraper
from ffxi_ah_scraper.parsers.item_parser import ItemParser
from ffxi_ah_scraper.exporters.json_exporter import JSONExporter
from ffxi_ah_scraper.exporters.csv_exporter import CSVExporter
from ffxi_ah_scraper.utils.config_loader import load_config
from ffxi_ah_scraper.utils.logger_setup import setup_logger
from loguru import logger


def scrape_item(scraper, item_url: str, save_html: bool = True) -> Dict[str, Any]:
    """
    Scrape a single item page

    Args:
        scraper: Scraper instance
        item_url: URL of the item to scrape
        save_html: Whether to save raw HTML

    Returns:
        Dictionary containing parsed item data
    """
    logger.info(f"Scraping item: {item_url}")

    # Scrape the page
    html = scraper.scrape_with_retry(item_url)

    if not html:
        logger.error(f"Failed to scrape {item_url}")
        return {}

    # Save raw HTML if requested
    if save_html:
        item_id = item_url.split("/")[-1]
        scraper.save_html(html, f"item_{item_id}.html")

    # Parse the HTML
    parser = ItemParser(html)
    item_data = parser.extract_item_data()

    return item_data


def scrape_search_results(scraper, search_url: str) -> List[Dict[str, str]]:
    """
    Scrape search results page

    Args:
        scraper: Scraper instance
        search_url: URL of the search results

    Returns:
        List of items found in search results
    """
    logger.info(f"Scraping search results: {search_url}")

    html = scraper.scrape_with_retry(search_url)

    if not html:
        logger.error(f"Failed to scrape search results")
        return []

    parser = ItemParser(html)
    items = parser.extract_search_results()

    return items


def main():
    """Main execution function"""
    try:
        # Load configuration
        config = load_config("config.yaml")

        # Setup logger
        setup_logger(config)

        logger.info("=" * 60)
        logger.info("FFXI Auction House Scraper Started")
        logger.info("=" * 60)

        # Determine which scraper to use
        browser_type = config.get("scraper", {}).get("browser_type", "playwright")

        # Initialize scraper
        if browser_type == "playwright":
            ScraperClass = PlaywrightScraper
        elif browser_type == "selenium":
            ScraperClass = SeleniumScraper
        else:
            logger.error(f"Unknown browser type: {browser_type}")
            return

        # Initialize exporters
        export_format = config.get("export", {}).get("format", "both")
        output_dir = config.get("export", {}).get("output_dir", "data/processed")

        json_exporter = None
        csv_exporter = None

        if export_format in ["json", "both"]:
            json_exporter = JSONExporter(output_dir)

        if export_format in ["csv", "both"]:
            csv_exporter = CSVExporter(output_dir)

        # Example: Scrape item data from ffxiah.com
        with ScraperClass(config) as scraper:
            # Example 1: Scrape a specific item (Warrior Die)
            item_url = "https://www.ffxiah.com/item/5477/warrior-die"
            logger.info(f"Scraping example item: {item_url}")

            item_data = scrape_item(
                scraper,
                item_url,
                save_html=config.get("export", {}).get("save_raw_html", True)
            )

            if item_data:
                logger.info(f"Successfully scraped: {item_data.get('item_name')}")
                logger.info(f"  - Item ID: {item_data.get('item_id')}")
                logger.info(f"  - Category: {item_data.get('category')}")
                logger.info(f"  - Median Price: {item_data.get('stock_data', {}).get('median_price'):,} gil")
                logger.info(f"  - Stock: {item_data.get('stock_data', {}).get('current_stock')}")
                logger.info(f"  - Sales Rate: {item_data.get('stock_data', {}).get('sales_rate')}")

                if json_exporter:
                    json_exporter.export_single(item_data, "warrior_die")
                    logger.info("Exported to JSON")

                if csv_exporter:
                    csv_exporter.export_single(item_data, "warrior_die")
                    logger.info("Exported to CSV")
            else:
                logger.error("Failed to scrape item")

            # Example 2: Uncomment to scrape multiple items
            # dice_urls = [
            #     "https://www.ffxiah.com/item/5477/warrior-die",
            #     "https://www.ffxiah.com/item/5478/monk-die",
            #     "https://www.ffxiah.com/item/5479/white-mage-die",
            # ]
            #
            # all_items_data = []
            # for item_url in dice_urls:
            #     item_data = scrape_item(scraper, item_url, save_html=True)
            #     if item_data:
            #         all_items_data.append(item_data)
            #
            # if all_items_data and json_exporter:
            #     json_exporter.export(all_items_data, "dice_items")
            #
            # if all_items_data and csv_exporter:
            #     csv_exporter.export(all_items_data, "dice_items")

            logger.info("Scraping complete!")

        logger.info("=" * 60)
        logger.info("FFXI Auction House Scraper Finished")
        logger.info("=" * 60)

    except KeyboardInterrupt:
        logger.warning("Scraper interrupted by user")
        sys.exit(0)

    except Exception as e:
        logger.exception(f"An error occurred: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()

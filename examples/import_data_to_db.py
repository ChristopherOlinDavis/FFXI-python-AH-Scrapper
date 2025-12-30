#!/usr/bin/env python3
"""
Example: Import scraped data into PostgreSQL database

This script demonstrates how to import scraped JSON data into the database.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from loguru import logger

from ffxi_ah_scraper.database import DatabaseManager
from ffxi_ah_scraper.database.importers import DataImporter


def main():
    """Import example data"""
    # Initialize database
    logger.info("Connecting to database...")
    db_manager = DatabaseManager()
    db_manager.init_engine()

    # Get data files
    data_dir = Path(__file__).parent.parent / "data" / "processed"
    ffxiah_file = data_dir / "warrior_die_live_test.json"
    wiki_file = data_dir / "warrior_die_bg_wiki_test.json"

    if not ffxiah_file.exists():
        logger.error(f"FFXIAH data file not found: {ffxiah_file}")
        logger.info("Please run test_live_scrape.py first to generate data")
        return

    # Import data
    with db_manager.get_session() as session:
        importer = DataImporter(session)

        logger.info("Importing data...")
        stats = importer.import_from_json_files(ffxiah_file, wiki_file)

        logger.success("Import complete!")
        logger.info(f"  Items: {stats['items']}")
        logger.info(f"  Price history records: {stats['prices']}")
        logger.info(f"  Market stats: {stats['stats']}")
        logger.info(f"  NPC vendors: {stats['vendors']}")
        logger.info(f"  Monster drops: {stats['drops']}")
        logger.info(f"  Quest rewards: {stats['quests']}")

    # Query and display data
    logger.info("\nQuerying database...")
    with db_manager.get_session() as session:
        from ffxi_ah_scraper.database import Item, MarketStats, NPCVendor

        # Get item
        item = session.query(Item).filter_by(name="Warrior Die").first()
        if item:
            logger.info(f"\nItem: {item.name} (ID: {item.item_id})")
            logger.info(f"  Category: {item.category}")
            logger.info(f"  BG Wiki: {item.bg_wiki_url}")

            # Get market stats
            stats = session.query(MarketStats).filter_by(item_id=item.item_id).all()
            if stats:
                logger.info(f"\nMarket Statistics ({len(stats)} servers):")
                for stat in stats[:5]:  # Show first 5
                    logger.info(
                        f"  {stat.server_name}: {stat.median_price:,} gil (stock: {stat.current_stock})"
                    )

            # Get vendors
            vendors = session.query(NPCVendor).filter_by(item_id=item.item_id).all()
            if vendors:
                logger.info(f"\nNPC Vendors ({len(vendors)}):")
                for vendor in vendors:
                    logger.info(
                        f"  {vendor.npc_name} in {vendor.zone}: {vendor.price:,} gil"
                    )

    db_manager.close()
    logger.success("\n✅ Example complete!")


if __name__ == "__main__":
    main()

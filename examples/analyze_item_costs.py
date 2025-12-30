#!/usr/bin/env python3
"""
Example: Analyze item acquisition costs

This script demonstrates the cost analyzer to find the cheapest way to acquire items.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from loguru import logger

from ffxi_ah_scraper.analyzers import CostAnalyzer
from ffxi_ah_scraper.database import DatabaseManager, Item


def main():
    """Analyze item costs"""
    # Initialize database
    logger.info("Connecting to database...")
    db_manager = DatabaseManager()
    db_manager.init_engine()

    with db_manager.get_session() as session:
        # Find an item to analyze
        item = session.query(Item).filter_by(name="Warrior Die").first()

        if not item:
            logger.error("Item not found in database")
            logger.info("Please run examples/import_data_to_db.py first")
            return

        # Create analyzer
        analyzer = CostAnalyzer(session)

        # Analyze and print
        analyzer.print_analysis(item.item_id)

        # Save analysis to database
        logger.info("\nSaving analysis to database...")
        cost_record = analyzer.save_analysis(item.item_id, "Asura")
        session.commit()

        logger.success(f"\n✅ Analysis complete!")
        logger.info(f"Recommended method: {cost_record.recommended_method}")
        logger.info(f"Potential savings: {cost_record.cost_savings:,} gil")

    db_manager.close()


if __name__ == "__main__":
    main()

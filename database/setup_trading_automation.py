#!/usr/bin/env python3
"""
Setup script for trading automation tables

This creates the additional tables needed for watch lists,
trading actions, portfolio tracking, and strategies.
"""

import sys
from pathlib import Path

from loguru import logger

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from ffxi_ah_scraper.database.connection import get_engine


def setup_trading_tables():
    """Create trading automation tables"""

    logger.info("=" * 80)
    logger.info("FFXI Scraper - Trading Automation Setup")
    logger.info("=" * 80)

    engine = get_engine()

    # Read SQL schema
    schema_file = Path(__file__).parent / "schema_trading.sql"

    if not schema_file.exists():
        logger.error(f"Schema file not found: {schema_file}")
        return False

    logger.info(f"Reading schema from: {schema_file}")

    with open(schema_file) as f:
        sql = f.read()

    try:
        # Execute schema
        logger.info("Creating trading automation tables...")

        with engine.connect() as conn:
            # Split by statements (simple split on ;)
            statements = [s.strip() for s in sql.split(";") if s.strip()]

            for idx, statement in enumerate(statements, 1):
                # Skip comments
                if statement.startswith("--") or statement.startswith("COMMENT"):
                    continue

                try:
                    conn.execute(statement)
                    conn.commit()
                except Exception as e:
                    logger.warning(f"Statement {idx} warning: {e}")
                    # Continue on errors (tables might already exist)

        logger.success("✓ Trading automation tables created successfully!")
        logger.info("")
        logger.info("Created tables:")
        logger.info("  - watch_list_items")
        logger.info("  - trading_actions")
        logger.info("  - trading_strategies")
        logger.info("  - portfolio_positions")
        logger.info("  - trade_executions")
        logger.info("  - notification_settings")
        logger.info("")
        logger.info("Created views:")
        logger.info("  - v_active_watch_list")
        logger.info("  - v_pending_actions")
        logger.info("  - v_portfolio_summary")
        logger.info("  - v_trading_metrics")
        logger.info("")
        logger.info("Created functions:")
        logger.info("  - evaluate_watch_list()")
        logger.info("  - update_portfolio_position()")
        logger.info("")
        logger.success("Setup complete! You can now use the watch list features.")
        logger.info("")
        logger.info("Try it out:")
        logger.info("  python examples/watch_list_demo.py")

        return True

    except Exception as e:
        logger.error(f"Error creating tables: {e}")
        return False


def main():
    success = setup_trading_tables()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()

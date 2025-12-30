#!/usr/bin/env python3
"""
Example: Watch List & Trading Action Queue

This demonstrates the market automation features for monitoring
items and auto-generating buy/sell actions when conditions are met.

IMPORTANT: This system provides DATA and RECOMMENDATIONS only.
It does NOT interact with the game client or execute trades automatically.
You must manually execute all trades in-game.
"""

import sys
from pathlib import Path
from time import sleep

from loguru import logger

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from ffxi_ah_scraper.automation.watch_list import WatchList
from ffxi_ah_scraper.database.connection import get_session


def setup_rema_watch_list(watch_list: WatchList, server: str = "Asura"):
    """
    Example 1: REMA Material Auto-Buyer

    Monitor REMA materials and create buy actions when prices drop
    below your target thresholds.
    """
    logger.info("\n" + "=" * 80)
    logger.info("EXAMPLE 1: REMA Material Watch List")
    logger.info("=" * 80)

    # Alexandrite - buy if <= 15k, need 99
    watch_list.add_item(
        item_id=8711,  # Alexandrite
        server_name=server,
        strategy_type="buy_below",
        max_price=15000,  # Don't pay more than 15k
        target_quantity=99,  # Need 99 total
        max_budget=1485000,  # 99 * 15k
        min_stock=10,  # Only if at least 10 available
        min_velocity=0.5,  # Must sell at least 0.5/day
        notes="For Mythic weapon",
    )
    logger.info("✓ Added Alexandrite (max: 15k gil, qty: 99)")

    # Beitetsu - buy if <= 25k, need 50
    watch_list.add_item(
        item_id=8712,  # Beitetsu
        server_name=server,
        strategy_type="buy_below",
        max_price=25000,
        target_quantity=50,
        max_budget=1250000,
        min_stock=5,
        min_velocity=0.3,
        notes="For Empyrean weapon",
    )
    logger.info("✓ Added Beitetsu (max: 25k gil, qty: 50)")

    # Heavy Metal - buy if <= 40k, need 30
    watch_list.add_item(
        item_id=3341,  # Heavy Metal (example ID)
        server_name=server,
        strategy_type="buy_below",
        max_price=40000,
        target_quantity=30,
        max_budget=1200000,
        min_stock=3,
        notes="For Relic weapon",
    )
    logger.info("✓ Added Heavy Metal (max: 40k gil, qty: 30)")


def setup_flip_watch_list(watch_list: WatchList, server: str = "Asura"):
    """
    Example 2: Market Flipping

    Monitor profitable items and auto-buy when underpriced.
    """
    logger.info("\n" + "=" * 80)
    logger.info("EXAMPLE 2: Flip Opportunity Watch List")
    logger.info("=" * 80)

    # Fire Crystals - buy cheap, sell for profit
    watch_list.add_item(
        item_id=4096,  # Fire Crystal
        server_name=server,
        strategy_type="buy_below",
        max_price=1200,  # Buy if <= 1200
        target_quantity=12,  # Stack of 12
        max_budget=15000,
        min_velocity=5.0,  # High velocity (fast turnover)
        notes="Flip target - resell @ 1500+",
    )
    logger.info("✓ Added Fire Crystal flip (buy: <=1200, sell: 1500+)")


def setup_sell_watch_list(watch_list: WatchList, server: str = "Asura"):
    """
    Example 3: Sell Alerts

    Monitor items you own and alert when prices reach your target.
    """
    logger.info("\n" + "=" * 80)
    logger.info("EXAMPLE 3: Sell Alert Watch List")
    logger.info("=" * 80)

    # Assume you have inventory to sell when price is good
    watch_list.add_item(
        item_id=4096,  # Fire Crystal (example)
        server_name=server,
        strategy_type="sell_above",
        min_price=1500,  # Sell if >= 1500
        target_quantity=12,
        notes="Owned inventory - sell when profitable",
    )
    logger.info("✓ Added Fire Crystal sell alert (min: 1500 gil)")


def monitor_watch_list(watch_list: WatchList, check_interval: int = 60):
    """
    Example 4: Continuous Monitoring

    Periodically check watch list and generate actions.
    """
    logger.info("\n" + "=" * 80)
    logger.info("EXAMPLE 4: Continuous Monitoring")
    logger.info("=" * 80)
    logger.info(f"Checking every {check_interval} seconds")
    logger.info("Press Ctrl+C to stop")
    logger.info("")

    try:
        iteration = 0
        while True:
            iteration += 1
            logger.info(f"\n--- Check #{iteration} ---")

            # Check for triggers (dry_run=False to actually create actions)
            triggered = watch_list.check_triggers(dry_run=False)

            if triggered:
                logger.warning(f"Created {len(triggered)} new trading actions!")
                watch_list.print_pending_actions()
            else:
                logger.info("No triggers detected")

            # Wait before next check
            sleep(check_interval)

    except KeyboardInterrupt:
        logger.info("\nMonitoring stopped by user")


def main():
    """Main demo"""

    SERVER = "Asura"

    logger.info("=" * 80)
    logger.info("🎯 FFXI WATCH LIST & TRADING AUTOMATION DEMO")
    logger.info("=" * 80)
    logger.info("")
    logger.info("⚠️  IMPORTANT: This is a DATA-ONLY system!")
    logger.info("   - It monitors prices and generates recommendations")
    logger.info("   - It does NOT execute trades automatically")
    logger.info("   - You must manually execute all actions in-game")
    logger.info("")

    # Check if trading tables exist
    logger.info("Checking for trading automation tables...")
    session = get_session()

    try:
        watch_list = WatchList(session)

        # Set up different watch list examples
        setup_rema_watch_list(watch_list, SERVER)
        setup_flip_watch_list(watch_list, SERVER)
        setup_sell_watch_list(watch_list, SERVER)

        # Show current watch list
        logger.info("\n")
        watch_list.print_watch_list()

        # Check for triggers once
        logger.info("\n" + "=" * 80)
        logger.info("CHECKING FOR TRIGGERS (dry run)")
        logger.info("=" * 80)
        triggered = watch_list.check_triggers(dry_run=True)

        if triggered:
            logger.info(f"\n✅ Found {len(triggered)} triggered actions!")
            logger.info(
                "Run with dry_run=False to actually create these actions in the queue"
            )
        else:
            logger.info("\nℹ️  No conditions met yet")
            logger.info(
                "Market prices are above your targets. Keep monitoring!"
            )

        # Show pending actions (if any)
        logger.info("\n")
        watch_list.print_pending_actions()

        # Ask if user wants to start continuous monitoring
        logger.info("\n" + "=" * 80)
        logger.info("CONTINUOUS MONITORING")
        logger.info("=" * 80)
        logger.info(
            "To start continuous monitoring, uncomment the line below in the code:"
        )
        logger.info("  # monitor_watch_list(watch_list, check_interval=60)")
        logger.info("")
        logger.info("Or run your own monitoring loop:")
        logger.info("")
        logger.info("  while True:")
        logger.info("      watch_list.check_triggers(dry_run=False)")
        logger.info("      sleep(900)  # Check every 15 minutes")
        logger.info("")

        # Uncomment to start continuous monitoring
        # monitor_watch_list(watch_list, check_interval=60)

        # Summary
        logger.info("\n" + "=" * 80)
        logger.info("📚 NEXT STEPS")
        logger.info("=" * 80)
        logger.info("1. Review your watch list items")
        logger.info("2. Adjust max_price/min_price thresholds as needed")
        logger.info("3. Check pending actions regularly:")
        logger.info("     actions = watch_list.get_pending_actions()")
        logger.info("4. Execute trades manually in-game")
        logger.info("5. Mark actions as executed (coming soon)")
        logger.info("")
        logger.info("🔧 CUSTOMIZATION:")
        logger.info("- Edit this script to add your own items")
        logger.info("- Adjust price thresholds and quantities")
        logger.info("- Set up monitoring scripts with cron/systemd")
        logger.info("")
        logger.info("📖 See docs/MARKET_AUTOMATION.md for full documentation")
        logger.info("=" * 80)

    finally:
        session.close()


if __name__ == "__main__":
    main()

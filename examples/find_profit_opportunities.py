#!/usr/bin/env python3
"""
Example: Finding profit opportunities

This script demonstrates how to use the ProfitAnalyzer to find
gil-making opportunities across crafting, vendor flips, and more.
"""

import sys
from pathlib import Path

from loguru import logger

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from ffxi_ah_scraper.analyzers.profit_analyzer import ProfitAnalyzer
from ffxi_ah_scraper.database.connection import get_session


def main():
    """Find and display profit opportunities"""

    # Configuration
    SERVER_NAME = "Asura"
    MIN_PROFIT = 5000  # Minimum 5k gil profit per unit
    MIN_VELOCITY = 0.1  # At least 0.1 sales/day
    MAX_INVESTMENT = 500000  # Max 500k gil investment

    logger.info("=" * 80)
    logger.info("🔍 FFXI PROFIT OPPORTUNITY FINDER")
    logger.info("=" * 80)
    logger.info(f"Server: {SERVER_NAME}")
    logger.info(f"Min profit: {MIN_PROFIT:,} gil/unit")
    logger.info(f"Min velocity: {MIN_VELOCITY} sales/day")
    logger.info(f"Max investment: {MAX_INVESTMENT:,} gil")
    logger.info("")

    # Connect to database
    session = get_session()

    try:
        analyzer = ProfitAnalyzer(session)

        # Example 1: Find all opportunities
        logger.info("\n" + "=" * 80)
        logger.info("EXAMPLE 1: All Profit Opportunities (Top 10)")
        logger.info("=" * 80)

        analyzer.print_opportunity_report(
            server_name=SERVER_NAME,
            limit=10
        )

        # Example 2: Crafting opportunities only
        logger.info("\n" + "=" * 80)
        logger.info("EXAMPLE 2: Best Crafting Profits")
        logger.info("=" * 80)

        analyzer.print_opportunity_report(
            server_name=SERVER_NAME,
            limit=5,
            method_filter="craft"
        )

        # Example 3: Vendor flips (easy money)
        logger.info("\n" + "=" * 80)
        logger.info("EXAMPLE 3: Vendor Flip Opportunities")
        logger.info("=" * 80)

        analyzer.print_opportunity_report(
            server_name=SERVER_NAME,
            limit=5,
            method_filter="vendor_flip"
        )

        # Example 4: Low investment, quick turnover
        logger.info("\n" + "=" * 80)
        logger.info("EXAMPLE 4: Low Investment, Quick Flips")
        logger.info("=" * 80)

        quick_flips = analyzer.find_all_opportunities(
            server_name=SERVER_NAME,
            min_profit=1000,  # Lower profit threshold
            min_velocity=1.0,  # But higher velocity
            max_investment=50000  # Low investment
        )

        if quick_flips:
            logger.info(f"\nFound {len(quick_flips)} quick flip opportunities:")
            for idx, op in enumerate(quick_flips[:10], 1):
                logger.info(f"\n{idx}. {op.item_name}")
                logger.info(f"   Investment: {op.investment_required:,} gil")
                logger.info(f"   Profit: {op.profit_per_unit:,} gil ({op.profit_margin_pct:.1f}%)")
                logger.info(f"   Velocity: {op.sales_per_day:.2f}/day")
                logger.info(f"   Daily profit: {op.estimated_daily_profit:,} gil")
                logger.info(f"   Method: {op.method}")
        else:
            logger.warning("No quick flip opportunities found")

        # Example 5: High profit, don't care about investment
        logger.info("\n" + "=" * 80)
        logger.info("EXAMPLE 5: High Profit Margins (Investment Unlimited)")
        logger.info("=" * 80)

        high_profit = analyzer.find_all_opportunities(
            server_name=SERVER_NAME,
            min_profit=50000,  # 50k+ profit
            min_velocity=0.05,  # Lower velocity OK
            max_investment=None  # No investment limit
        )

        if high_profit:
            logger.info(f"\nFound {len(high_profit)} high-profit opportunities:")
            for idx, op in enumerate(high_profit[:10], 1):
                logger.info(f"\n{idx}. {op.item_name}")
                logger.info(f"   Profit: {op.profit_per_unit:,} gil/unit")
                logger.info(f"   Margin: {op.profit_margin_pct:.1f}%")
                logger.info(f"   Investment: {op.investment_required:,} gil")
                logger.info(f"   Method: {op.method}")
                logger.info(f"   Competition: {op.competition_level}")
                logger.info(f"   Risk: {op.risk_level}")
        else:
            logger.warning("No high-profit opportunities found")

        # Example 6: Compare different methods
        logger.info("\n" + "=" * 80)
        logger.info("EXAMPLE 6: Method Comparison")
        logger.info("=" * 80)

        all_ops = analyzer.find_all_opportunities(
            server_name=SERVER_NAME,
            min_profit=MIN_PROFIT,
            min_velocity=MIN_VELOCITY
        )

        # Group by method
        methods = {}
        for op in all_ops:
            if op.method not in methods:
                methods[op.method] = []
            methods[op.method].append(op)

        logger.info("\nOpportunities by method:")
        for method, ops in methods.items():
            avg_profit = sum(o.profit_per_unit for o in ops) / len(ops)
            avg_margin = sum(o.profit_margin_pct for o in ops) / len(ops)
            total_daily = sum(o.estimated_daily_profit for o in ops)

            logger.info(f"\n{method.replace('_', ' ').title()}:")
            logger.info(f"  Count: {len(ops)}")
            logger.info(f"  Avg profit/unit: {avg_profit:,.0f} gil")
            logger.info(f"  Avg margin: {avg_margin:.1f}%")
            logger.info(f"  Total daily profit potential: {total_daily:,} gil")

        # Summary
        logger.info("\n" + "=" * 80)
        logger.info("📊 SUMMARY")
        logger.info("=" * 80)
        logger.info(f"Total opportunities found: {len(all_ops)}")

        if all_ops:
            total_potential = sum(o.estimated_daily_profit for o in all_ops)
            best_opportunity = all_ops[0]

            logger.info(f"Total daily profit potential: {total_potential:,} gil/day")
            logger.info(f"\n🏆 Best opportunity: {best_opportunity.item_name}")
            logger.info(f"   Method: {best_opportunity.method}")
            logger.info(f"   Profit: {best_opportunity.profit_per_unit:,} gil/unit")
            logger.info(f"   Daily profit: {best_opportunity.estimated_daily_profit:,} gil")
            logger.info(f"   Investment: {best_opportunity.investment_required:,} gil")

        logger.info("\n" + "=" * 80)
        logger.info("💡 TIP: Adjust MIN_PROFIT, MIN_VELOCITY, and MAX_INVESTMENT")
        logger.info("         at the top of this script to customize your search!")
        logger.info("=" * 80)

    finally:
        session.close()


if __name__ == "__main__":
    main()

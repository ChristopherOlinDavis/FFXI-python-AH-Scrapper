"""Price change tracking and alerting"""

from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, List, Optional

from loguru import logger
from sqlalchemy import desc
from sqlalchemy.orm import Session

from ..database.models import MarketStats, PriceAlert, PriceHistory


class PriceTracker:
    """Track price changes and generate alerts"""

    # Thresholds for price change alerts
    SPIKE_THRESHOLD = 25.0  # % increase to be considered a spike
    DROP_THRESHOLD = 25.0  # % decrease to be considered a drop
    SIGNIFICANT_CHANGE = 10.0  # % change to log

    def __init__(self, session: Session):
        """
        Initialize price tracker

        Args:
            session: SQLAlchemy database session
        """
        self.session = session

    def check_price_changes(
        self, item_id: int, server_name: str, new_median_price: int
    ) -> Optional[PriceAlert]:
        """
        Check for significant price changes and create alerts

        Args:
            item_id: Item ID
            server_name: Server name
            new_median_price: New median price

        Returns:
            PriceAlert if significant change detected, None otherwise
        """
        # Get previous market stats
        prev_stats = (
            self.session.query(MarketStats)
            .filter_by(item_id=item_id, server_name=server_name)
            .first()
        )

        if not prev_stats or prev_stats.median_price is None:
            logger.debug(f"No previous price data for item {item_id} on {server_name}")
            return None

        old_price = prev_stats.median_price

        if old_price == 0:
            return None

        # Calculate change percentage
        change_pct = ((new_median_price - old_price) / old_price) * 100

        if abs(change_pct) < self.SIGNIFICANT_CHANGE:
            logger.debug(
                f"Price change {change_pct:.1f}% not significant enough to alert"
            )
            return None

        # Determine change type
        if change_pct >= self.SPIKE_THRESHOLD:
            change_type = "spike"
        elif change_pct <= -self.DROP_THRESHOLD:
            change_type = "drop"
        else:
            change_type = "steady"

        # Create alert
        alert = PriceAlert(
            item_id=item_id,
            server_name=server_name,
            old_median_price=old_price,
            new_median_price=new_median_price,
            price_change_pct=Decimal(str(round(change_pct, 2))),
            change_type=change_type,
        )

        self.session.add(alert)
        self.session.flush()

        # Log alert
        direction = "↑" if change_pct > 0 else "↓"
        logger.warning(
            f"PRICE ALERT: Item {item_id} on {server_name}: "
            f"{old_price:,} → {new_median_price:,} gil ({direction}{abs(change_pct):.1f}%)"
        )

        return alert

    def get_recent_alerts(
        self,
        item_id: Optional[int] = None,
        server_name: Optional[str] = None,
        hours: int = 24,
        limit: int = 100,
    ) -> List[PriceAlert]:
        """
        Get recent price alerts

        Args:
            item_id: Optional item ID filter
            server_name: Optional server filter
            hours: Hours to look back
            limit: Maximum number of alerts

        Returns:
            List of PriceAlert objects
        """
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)

        query = self.session.query(PriceAlert).filter(
            PriceAlert.detected_at >= cutoff_time
        )

        if item_id:
            query = query.filter_by(item_id=item_id)

        if server_name:
            query = query.filter_by(server_name=server_name)

        alerts = query.order_by(desc(PriceAlert.detected_at)).limit(limit).all()

        return alerts

    def get_trending_items(
        self, server_name: str, change_type: str = "spike", limit: int = 10
    ) -> List[Dict]:
        """
        Get items with significant price changes

        Args:
            server_name: Server name
            change_type: "spike", "drop", or "steady"
            limit: Number of items to return

        Returns:
            List of dicts with item and price change info
        """
        # Get recent alerts
        recent_alerts = (
            self.session.query(PriceAlert)
            .filter_by(server_name=server_name, change_type=change_type)
            .filter(
                PriceAlert.detected_at
                >= datetime.utcnow() - timedelta(hours=24)
            )
            .order_by(desc(PriceAlert.price_change_pct))
            .limit(limit)
            .all()
        )

        trending = []
        for alert in recent_alerts:
            from ..database.models import Item

            item = self.session.query(Item).filter_by(item_id=alert.item_id).first()

            trending.append(
                {
                    "item_id": alert.item_id,
                    "item_name": item.name if item else f"Item {alert.item_id}",
                    "old_price": alert.old_median_price,
                    "new_price": alert.new_median_price,
                    "change_pct": float(alert.price_change_pct),
                    "change_type": alert.change_type,
                    "detected_at": alert.detected_at,
                }
            )

        return trending

    def analyze_price_volatility(
        self, item_id: int, server_name: str, days: int = 30
    ) -> Dict:
        """
        Analyze price volatility over time

        Args:
            item_id: Item ID
            server_name: Server name
            days: Number of days to analyze

        Returns:
            Dict with volatility metrics
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days)

        # Get price history
        prices = (
            self.session.query(PriceHistory)
            .filter_by(item_id=item_id, server_name=server_name)
            .filter(PriceHistory.sale_date >= cutoff_date)
            .order_by(PriceHistory.sale_date)
            .all()
        )

        if len(prices) < 2:
            return {
                "volatility": "unknown",
                "sample_size": len(prices),
                "min_price": None,
                "max_price": None,
                "price_range": None,
                "coefficient_of_variation": None,
            }

        price_values = [p.sale_price for p in prices]
        min_price = min(price_values)
        max_price = max(price_values)
        avg_price = sum(price_values) / len(price_values)

        # Calculate coefficient of variation (std dev / mean)
        variance = sum((x - avg_price) ** 2 for x in price_values) / len(price_values)
        std_dev = variance**0.5

        if avg_price > 0:
            cv = (std_dev / avg_price) * 100
        else:
            cv = 0

        # Categorize volatility
        if cv < 10:
            volatility = "low"
        elif cv < 25:
            volatility = "medium"
        else:
            volatility = "high"

        return {
            "volatility": volatility,
            "sample_size": len(prices),
            "min_price": min_price,
            "max_price": max_price,
            "avg_price": int(avg_price),
            "price_range": max_price - min_price,
            "coefficient_of_variation": round(cv, 2),
            "std_deviation": round(std_dev, 2),
        }

    def get_price_trends(
        self, item_id: int, server_name: str, days: int = 7
    ) -> Dict:
        """
        Analyze price trends

        Args:
            item_id: Item ID
            server_name: Server name
            days: Number of days to analyze

        Returns:
            Dict with trend information
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days)

        # Get price history
        prices = (
            self.session.query(PriceHistory)
            .filter_by(item_id=item_id, server_name=server_name)
            .filter(PriceHistory.sale_date >= cutoff_date)
            .order_by(PriceHistory.sale_date)
            .all()
        )

        if len(prices) < 2:
            return {"trend": "unknown", "sample_size": len(prices)}

        # Calculate simple linear trend
        price_values = [p.sale_price for p in prices]
        first_half_avg = sum(price_values[: len(price_values) // 2]) / (
            len(price_values) // 2
        )
        second_half_avg = sum(price_values[len(price_values) // 2 :]) / (
            len(price_values) - len(price_values) // 2
        )

        change = second_half_avg - first_half_avg

        if abs(change) < first_half_avg * 0.05:  # Less than 5% change
            trend = "stable"
        elif change > 0:
            trend = "rising"
        else:
            trend = "falling"

        return {
            "trend": trend,
            "sample_size": len(prices),
            "first_period_avg": int(first_half_avg),
            "second_period_avg": int(second_half_avg),
            "change": int(change),
            "change_pct": round((change / first_half_avg) * 100, 2)
            if first_half_avg > 0
            else 0,
        }

    def print_alert_summary(self, hours: int = 24):
        """
        Print summary of recent price alerts

        Args:
            hours: Hours to look back
        """
        alerts = self.get_recent_alerts(hours=hours)

        logger.info("=" * 70)
        logger.info(f"PRICE ALERTS - Last {hours} hours")
        logger.info("=" * 70)

        if not alerts:
            logger.info("No price alerts found")
            return

        # Group by type
        spikes = [a for a in alerts if a.change_type == "spike"]
        drops = [a for a in alerts if a.change_type == "drop"]
        steady = [a for a in alerts if a.change_type == "steady"]

        if spikes:
            logger.info(f"\n🔥 PRICE SPIKES ({len(spikes)}):")
            for alert in spikes[:5]:  # Show top 5
                from ..database.models import Item

                item = (
                    self.session.query(Item).filter_by(item_id=alert.item_id).first()
                )
                item_name = item.name if item else f"Item {alert.item_id}"

                logger.info(
                    f"  {item_name} on {alert.server_name}: "
                    f"{alert.old_median_price:,} → {alert.new_median_price:,} gil "
                    f"(+{alert.price_change_pct}%)"
                )

        if drops:
            logger.info(f"\n📉 PRICE DROPS ({len(drops)}):")
            for alert in drops[:5]:
                from ..database.models import Item

                item = (
                    self.session.query(Item).filter_by(item_id=alert.item_id).first()
                )
                item_name = item.name if item else f"Item {alert.item_id}"

                logger.info(
                    f"  {item_name} on {alert.server_name}: "
                    f"{alert.old_median_price:,} → {alert.new_median_price:,} gil "
                    f"({alert.price_change_pct}%)"
                )

        logger.info("=" * 70)

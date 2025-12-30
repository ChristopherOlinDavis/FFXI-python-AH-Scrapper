"""Watch list manager for tracking items and triggering actions"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional

from loguru import logger
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..database.models import Item, MarketStats


class WatchListItem:
    """Configuration for a watched item"""

    def __init__(
        self,
        item_id: int,
        server_name: str,
        strategy_type: str,
        max_price: Optional[int] = None,
        min_price: Optional[int] = None,
        target_quantity: Optional[int] = None,
        max_budget: Optional[int] = None,
        min_stock: Optional[int] = None,
        min_velocity: Optional[float] = None,
        strategy_config: Optional[Dict] = None,
    ):
        self.item_id = item_id
        self.server_name = server_name
        self.strategy_type = strategy_type
        self.max_price = max_price
        self.min_price = min_price
        self.target_quantity = target_quantity or 1
        self.max_budget = max_budget
        self.min_stock = min_stock
        self.min_velocity = min_velocity
        self.strategy_config = strategy_config or {}


class WatchList:
    """Manage watch list and auto-generate trading actions"""

    def __init__(self, session: Session):
        self.session = session
        self._ensure_tables_exist()

    def _ensure_tables_exist(self):
        """Check if trading tables exist"""
        result = self.session.execute(
            text(
                """
            SELECT EXISTS (
                SELECT FROM information_schema.tables
                WHERE table_name = 'watch_list_items'
            )
        """
            )
        )
        exists = result.scalar()

        if not exists:
            logger.warning(
                "Trading automation tables not found. "
                "Run: psql -d ffxi_scraper -f database/schema_trading.sql"
            )

    def add_item(
        self,
        item_id: int,
        server_name: str,
        strategy_type: str = "buy_below",
        max_price: Optional[int] = None,
        min_price: Optional[int] = None,
        target_quantity: int = 1,
        max_budget: Optional[int] = None,
        min_stock: Optional[int] = None,
        min_velocity: Optional[float] = None,
        notes: Optional[str] = None,
    ) -> int:
        """
        Add item to watch list

        Args:
            item_id: Item ID to watch
            server_name: Server name
            strategy_type: 'buy_below', 'sell_above', 'flip', 'craft'
            max_price: Maximum buy price (for buy_below)
            min_price: Minimum sell price (for sell_above)
            target_quantity: How many to acquire
            max_budget: Maximum total spend
            min_stock: Minimum stock required
            min_velocity: Minimum sales/day required
            notes: Optional notes

        Returns:
            Watch list item ID
        """
        # Get item name for logging
        item = self.session.query(Item).filter_by(item_id=item_id).first()
        item_name = item.name if item else f"Item {item_id}"

        strategy_config = {
            "min_stock": min_stock,
            "min_velocity": min_velocity,
        }

        result = self.session.execute(
            text(
                """
            INSERT INTO watch_list_items (
                item_id, server_name, strategy_type, strategy_config,
                max_price, min_price, target_quantity, max_budget, notes
            ) VALUES (
                :item_id, :server_name, :strategy_type, :config::jsonb,
                :max_price, :min_price, :target_quantity, :max_budget, :notes
            )
            ON CONFLICT (item_id, server_name, strategy_type)
            DO UPDATE SET
                max_price = EXCLUDED.max_price,
                min_price = EXCLUDED.min_price,
                target_quantity = EXCLUDED.target_quantity,
                max_budget = EXCLUDED.max_budget,
                strategy_config = EXCLUDED.strategy_config,
                is_active = TRUE,
                updated_at = NOW()
            RETURNING id
        """
            ),
            {
                "item_id": item_id,
                "server_name": server_name,
                "strategy_type": strategy_type,
                "config": str(strategy_config),
                "max_price": max_price,
                "min_price": min_price,
                "target_quantity": target_quantity,
                "max_budget": max_budget,
                "notes": notes,
            },
        )
        self.session.commit()

        watch_id = result.scalar()

        logger.info(
            f"Added {item_name} to watch list (strategy: {strategy_type}, "
            f"max_price: {max_price:,} gil)" if max_price else f"Added {item_name}"
        )

        return watch_id

    def remove_item(self, item_id: int, server_name: str):
        """Remove item from watch list (deactivate)"""
        self.session.execute(
            text(
                """
            UPDATE watch_list_items
            SET is_active = FALSE, updated_at = NOW()
            WHERE item_id = :item_id AND server_name = :server_name
        """
            ),
            {"item_id": item_id, "server_name": server_name},
        )
        self.session.commit()
        logger.info(f"Removed item {item_id} from watch list on {server_name}")

    def check_triggers(self, dry_run: bool = True) -> List[Dict]:
        """
        Check all active watch list items for trigger conditions

        Args:
            dry_run: If True, don't create actions (just return what would be created)

        Returns:
            List of triggered actions
        """
        # Get active watch list with current market data
        result = self.session.execute(
            text(
                """
            SELECT * FROM v_active_watch_list
            WHERE conditions_met = TRUE
        """
            )
        )

        triggered_actions = []

        for row in result:
            # Additional validation
            strategy_config = row.strategy_config if hasattr(row, "strategy_config") else {}
            min_stock = strategy_config.get("min_stock")
            min_velocity = strategy_config.get("min_velocity")

            # Check stock requirement
            if min_stock and (row.current_stock or 0) < min_stock:
                logger.debug(
                    f"Skipping {row.item_name}: stock {row.current_stock} < {min_stock}"
                )
                continue

            # Check velocity requirement
            if min_velocity and (row.sales_per_day or 0) < min_velocity:
                logger.debug(
                    f"Skipping {row.item_name}: velocity {row.sales_per_day} < {min_velocity}"
                )
                continue

            # Calculate quantity and total cost
            quantity = min(
                row.target_quantity,
                row.current_stock or row.target_quantity,
            )

            if row.strategy_type == "buy_below":
                total_cost = quantity * row.current_price

                # Check budget
                if row.max_budget and total_cost > row.max_budget:
                    quantity = row.max_budget // row.current_price
                    total_cost = quantity * row.current_price

                if quantity == 0:
                    logger.debug(f"Skipping {row.item_name}: exceeds budget")
                    continue

                action = {
                    "watch_list_item_id": row.id,
                    "item_id": row.item_id,
                    "item_name": row.item_name,
                    "server_name": row.server_name,
                    "action_type": "buy",
                    "target_price": row.current_price,
                    "quantity": quantity,
                    "total_cost": total_cost,
                    "trigger_reason": f"Price {row.current_price:,} <= max {row.max_price:,}",
                    "market_snapshot": {
                        "median_price": row.current_price,
                        "stock": row.current_stock,
                        "velocity": float(row.sales_per_day or 0),
                    },
                }

                triggered_actions.append(action)

                logger.warning(
                    f"🎯 TRIGGER: {row.item_name} on {row.server_name}\n"
                    f"   Action: BUY {quantity}x @ {row.current_price:,} gil "
                    f"(total: {total_cost:,} gil)\n"
                    f"   Reason: {action['trigger_reason']}"
                )

            elif row.strategy_type == "sell_above":
                total_value = quantity * row.current_price

                action = {
                    "watch_list_item_id": row.id,
                    "item_id": row.item_id,
                    "item_name": row.item_name,
                    "server_name": row.server_name,
                    "action_type": "sell",
                    "target_price": row.current_price,
                    "quantity": quantity,
                    "total_cost": total_value,
                    "trigger_reason": f"Price {row.current_price:,} >= min {row.min_price:,}",
                    "market_snapshot": {
                        "median_price": row.current_price,
                        "stock": row.current_stock,
                        "velocity": float(row.sales_per_day or 0),
                    },
                }

                triggered_actions.append(action)

                logger.warning(
                    f"🎯 TRIGGER: {row.item_name} on {row.server_name}\n"
                    f"   Action: SELL {quantity}x @ {row.current_price:,} gil "
                    f"(total: {total_value:,} gil)\n"
                    f"   Reason: {action['trigger_reason']}"
                )

        # Create actions in database (unless dry run)
        if triggered_actions and not dry_run:
            for action in triggered_actions:
                self._create_action(action)

        return triggered_actions

    def _create_action(self, action: Dict) -> int:
        """Create a trading action in the queue"""
        expires_at = datetime.utcnow() + timedelta(hours=24)  # 24h expiry

        result = self.session.execute(
            text(
                """
            INSERT INTO trading_actions (
                watch_list_item_id, item_id, server_name, action_type,
                target_price, quantity, total_cost, trigger_reason,
                market_snapshot, expires_at, priority
            ) VALUES (
                :watch_list_item_id, :item_id, :server_name, :action_type,
                :target_price, :quantity, :total_cost, :trigger_reason,
                :market_snapshot::jsonb, :expires_at, :priority
            )
            RETURNING id
        """
            ),
            {
                "watch_list_item_id": action["watch_list_item_id"],
                "item_id": action["item_id"],
                "server_name": action["server_name"],
                "action_type": action["action_type"],
                "target_price": action["target_price"],
                "quantity": action["quantity"],
                "total_cost": action["total_cost"],
                "trigger_reason": action["trigger_reason"],
                "market_snapshot": str(action["market_snapshot"]),
                "expires_at": expires_at,
                "priority": 0,
            },
        )

        # Update watch list trigger count
        self.session.execute(
            text(
                """
            UPDATE watch_list_items
            SET times_triggered = times_triggered + 1,
                last_triggered_at = NOW()
            WHERE id = :id
        """
            ),
            {"id": action["watch_list_item_id"]},
        )

        self.session.commit()

        action_id = result.scalar()
        logger.info(f"Created trading action #{action_id}")
        return action_id

    def get_pending_actions(self, limit: int = 50) -> List[Dict]:
        """Get pending actions from the queue"""
        result = self.session.execute(
            text(
                """
            SELECT * FROM v_pending_actions
            ORDER BY priority DESC, created_at ASC
            LIMIT :limit
        """
            ),
            {"limit": limit},
        )

        actions = []
        for row in result:
            actions.append(
                {
                    "id": row.id,
                    "item_id": row.item_id,
                    "item_name": row.item_name,
                    "server_name": row.server_name,
                    "action_type": row.action_type,
                    "target_price": row.target_price,
                    "quantity": row.quantity,
                    "total_cost": row.total_cost,
                    "priority": row.priority,
                    "trigger_reason": row.trigger_reason,
                    "created_at": row.created_at,
                    "current_market_price": row.current_market_price,
                    "action_status": row.action_status,
                }
            )

        return actions

    def print_pending_actions(self):
        """Print formatted list of pending actions"""
        actions = self.get_pending_actions()

        logger.info("=" * 80)
        logger.info(f"📋 PENDING TRADING ACTIONS ({len(actions)})")
        logger.info("=" * 80)

        if not actions:
            logger.info("No pending actions")
            return

        for idx, action in enumerate(actions, 1):
            status_icon = "✅" if action["action_status"] == "GOOD" else "⚠️"

            logger.info(f"\n{status_icon} #{idx}. {action['item_name']}")
            logger.info(f"   Action: {action['action_type'].upper()}")
            logger.info(
                f"   Quantity: {action['quantity']}x @ {action['target_price']:,} gil"
            )
            logger.info(f"   Total: {action['total_cost']:,} gil")
            logger.info(f"   Current market: {action['current_market_price']:,} gil")
            logger.info(f"   Status: {action['action_status']}")
            logger.info(f"   Reason: {action['trigger_reason']}")
            logger.info(f"   Created: {action['created_at']}")

        logger.info("\n" + "=" * 80)

    def get_watch_list(self) -> List[Dict]:
        """Get all active watch list items"""
        result = self.session.execute(
            text(
                """
            SELECT * FROM v_active_watch_list
            ORDER BY item_name
        """
            )
        )

        items = []
        for row in result:
            items.append(
                {
                    "id": row.id,
                    "item_id": row.item_id,
                    "item_name": row.item_name,
                    "server_name": row.server_name,
                    "strategy_type": row.strategy_type,
                    "max_price": row.max_price,
                    "min_price": row.min_price,
                    "target_quantity": row.target_quantity,
                    "current_price": row.current_price,
                    "current_stock": row.current_stock,
                    "sales_per_day": float(row.sales_per_day or 0),
                    "conditions_met": row.conditions_met,
                    "times_triggered": row.times_triggered,
                }
            )

        return items

    def print_watch_list(self):
        """Print formatted watch list"""
        items = self.get_watch_list()

        logger.info("=" * 80)
        logger.info(f"👁️  WATCH LIST ({len(items)} items)")
        logger.info("=" * 80)

        if not items:
            logger.info("Watch list is empty")
            return

        for item in items:
            status = "🎯 READY" if item["conditions_met"] else "⏳ Waiting"

            logger.info(f"\n{status} {item['item_name']}")
            logger.info(f"   Strategy: {item['strategy_type']}")

            if item["strategy_type"] == "buy_below":
                logger.info(f"   Target: Buy @ <= {item['max_price']:,} gil")
                logger.info(f"   Current: {item['current_price']:,} gil")
            elif item["strategy_type"] == "sell_above":
                logger.info(f"   Target: Sell @ >= {item['min_price']:,} gil")
                logger.info(f"   Current: {item['current_price']:,} gil")

            logger.info(f"   Quantity: {item['target_quantity']}")
            logger.info(f"   Stock: {item['current_stock']}")
            logger.info(f"   Velocity: {item['sales_per_day']:.2f}/day")
            logger.info(f"   Triggered: {item['times_triggered']} times")

        logger.info("\n" + "=" * 80)

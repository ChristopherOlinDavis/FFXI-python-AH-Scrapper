"""Data import utilities for loading scraped data into database"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from loguru import logger
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from .models import (
    AcquisitionCost,
    Item,
    MarketStats,
    MonsterDrop,
    NPCVendor,
    PriceHistory,
    QuestReward,
    ScrapeHistory,
)


class DataImporter:
    """Import scraped data into database"""

    def __init__(self, session: Session):
        """
        Initialize importer

        Args:
            session: SQLAlchemy session
        """
        self.session = session

    def import_item_from_ffxiah(self, item_data: Dict[str, Any]) -> Item:
        """
        Import item data from ffxiah scrape

        Args:
            item_data: Parsed item data from ffxiah

        Returns:
            Item: Created or updated Item instance
        """
        # Create or update item
        item = self.session.query(Item).filter_by(item_id=item_data["item_id"]).first()

        if not item:
            item = Item(
                item_id=item_data["item_id"],
                name=item_data["name"],
                category=item_data.get("category"),
                description=item_data.get("description"),
            )
            self.session.add(item)
            logger.info(f"Created new item: {item.name} (ID: {item.item_id})")
        else:
            item.name = item_data["name"]
            item.category = item_data.get("category")
            item.description = item_data.get("description")
            logger.debug(f"Updated item: {item.name}")

        # Update external links
        if "external_links" in item_data:
            links = item_data["external_links"]
            item.ffxiah_url = links.get("ffxiah")
            item.bg_wiki_url = links.get("bg_wiki")
            item.ffxiclopedia_url = links.get("ffxiclopedia")
            item.ffxidb_url = links.get("ffxidb")

        self.session.flush()
        return item

    def import_price_history(
        self, item_id: int, price_data: List[Dict[str, Any]], server_name: str = "Unknown"
    ) -> int:
        """
        Import price history data

        Args:
            item_id: Item ID
            price_data: List of price entries
            server_name: Server name

        Returns:
            int: Number of records imported
        """
        count = 0
        for entry in price_data:
            # Parse date
            sale_date = self._parse_date(entry.get("date"))
            if not sale_date:
                continue

            # Check if entry already exists
            exists = (
                self.session.query(PriceHistory)
                .filter_by(
                    item_id=item_id,
                    server_name=server_name,
                    sale_date=sale_date,
                    sale_price=entry.get("price", 0),
                )
                .first()
            )

            if not exists:
                price_entry = PriceHistory(
                    item_id=item_id,
                    server_name=server_name,
                    sale_price=entry.get("price", 0),
                    buyer_name=entry.get("buyer"),
                    quantity=entry.get("quantity", 1),
                    sale_date=sale_date,
                )
                self.session.add(price_entry)
                count += 1

        if count > 0:
            logger.info(f"Imported {count} price history records for item {item_id}")

        return count

    def import_market_stats(
        self, item_id: int, stock_data: Dict[str, Any], server_name: str = "Unknown"
    ) -> Optional[MarketStats]:
        """
        Import market statistics

        Args:
            item_id: Item ID
            stock_data: Stock/market data
            server_name: Server name

        Returns:
            MarketStats: Created or updated market stats
        """
        # Use upsert to handle existing records
        stmt = insert(MarketStats).values(
            item_id=item_id,
            server_name=server_name,
            current_stock=stock_data.get("current_stock", 0),
            median_price=stock_data.get("median_price"),
            min_price=stock_data.get("min_price"),
            max_price=stock_data.get("max_price"),
            average_price=stock_data.get("average_price"),
            last_sale_price=stock_data.get("last_price"),
            sales_rate=stock_data.get("sales_rate"),
            sales_per_day=stock_data.get("sales_per_day"),
            updated_at=datetime.utcnow(),
        )

        stmt = stmt.on_conflict_do_update(
            index_elements=["item_id", "server_name"],
            set_={
                "current_stock": stmt.excluded.current_stock,
                "median_price": stmt.excluded.median_price,
                "min_price": stmt.excluded.min_price,
                "max_price": stmt.excluded.max_price,
                "average_price": stmt.excluded.average_price,
                "last_sale_price": stmt.excluded.last_sale_price,
                "sales_rate": stmt.excluded.sales_rate,
                "sales_per_day": stmt.excluded.sales_per_day,
                "updated_at": stmt.excluded.updated_at,
            },
        )

        self.session.execute(stmt)
        logger.debug(f"Updated market stats for item {item_id} on {server_name}")

        return (
            self.session.query(MarketStats)
            .filter_by(item_id=item_id, server_name=server_name)
            .first()
        )

    def import_vendors_from_wiki(
        self, item_id: int, wiki_data: Dict[str, Any]
    ) -> int:
        """
        Import NPC vendor data from wiki

        Args:
            item_id: Item ID
            wiki_data: Wiki acquisition data

        Returns:
            int: Number of vendors imported
        """
        vendors = wiki_data.get("purchased_from", [])
        wiki_source = wiki_data.get("wiki_source", "unknown")
        count = 0

        for vendor_info in vendors:
            # Check if vendor already exists
            existing = (
                self.session.query(NPCVendor)
                .filter_by(
                    item_id=item_id,
                    npc_name=vendor_info.get("npc_name", ""),
                    zone=vendor_info.get("location", ""),
                )
                .first()
            )

            if not existing:
                # Parse price
                price_str = vendor_info.get("price", "0")
                price = self._parse_price(price_str)

                vendor = NPCVendor(
                    item_id=item_id,
                    npc_name=vendor_info.get("npc_name", "Unknown"),
                    zone=vendor_info.get("location", "Unknown"),
                    location=vendor_info.get("location"),
                    price=price,
                    wiki_source=wiki_source,
                )
                self.session.add(vendor)
                count += 1

        if count > 0:
            logger.info(f"Imported {count} NPC vendors for item {item_id}")

        return count

    def import_drops_from_wiki(self, item_id: int, wiki_data: Dict[str, Any]) -> int:
        """
        Import monster drop data from wiki

        Args:
            item_id: Item ID
            wiki_data: Wiki acquisition data

        Returns:
            int: Number of drops imported
        """
        drops = wiki_data.get("dropped_by", [])
        wiki_source = wiki_data.get("wiki_source", "unknown")
        count = 0

        for drop_info in drops:
            monster_name = drop_info.get("monster", drop_info.get("info", "Unknown"))

            # Check if drop already exists
            existing = (
                self.session.query(MonsterDrop)
                .filter_by(item_id=item_id, monster_name=monster_name)
                .first()
            )

            if not existing:
                drop = MonsterDrop(
                    item_id=item_id,
                    monster_name=monster_name,
                    zone=drop_info.get("location", drop_info.get("zone")),
                    drop_rate=drop_info.get("rate"),
                    wiki_source=wiki_source,
                )
                self.session.add(drop)
                count += 1

        if count > 0:
            logger.info(f"Imported {count} monster drops for item {item_id}")

        return count

    def import_quests_from_wiki(self, item_id: int, wiki_data: Dict[str, Any]) -> int:
        """
        Import quest reward data from wiki

        Args:
            item_id: Item ID
            wiki_data: Wiki acquisition data

        Returns:
            int: Number of quests imported
        """
        quests = wiki_data.get("quest_reward", [])
        wiki_source = wiki_data.get("wiki_source", "unknown")
        count = 0

        for quest_info in quests:
            quest_name = quest_info.get("quest_name", "Unknown")

            # Check if quest already exists
            existing = (
                self.session.query(QuestReward)
                .filter_by(item_id=item_id, quest_name=quest_name)
                .first()
            )

            if not existing:
                quest = QuestReward(
                    item_id=item_id,
                    quest_name=quest_name,
                    wiki_source=wiki_source,
                )
                self.session.add(quest)
                count += 1

        if count > 0:
            logger.info(f"Imported {count} quest rewards for item {item_id}")

        return count

    def log_scrape(
        self,
        scrape_type: str,
        url: str,
        status: str,
        item_id: Optional[int] = None,
        error_message: Optional[str] = None,
        response_time_ms: Optional[int] = None,
        content_size: Optional[int] = None,
    ) -> ScrapeHistory:
        """
        Log scraping activity

        Args:
            scrape_type: Type of scrape ("ffxiah", "bg_wiki", etc.)
            url: URL scraped
            status: Status ("success", "failed", "partial")
            item_id: Optional item ID
            error_message: Optional error message
            response_time_ms: Optional response time
            content_size: Optional content size

        Returns:
            ScrapeHistory: Created log entry
        """
        log_entry = ScrapeHistory(
            scrape_type=scrape_type,
            item_id=item_id,
            url=url,
            status=status,
            error_message=error_message,
            response_time_ms=response_time_ms,
            content_size_bytes=content_size,
        )
        self.session.add(log_entry)
        return log_entry

    def import_from_json_files(
        self, ffxiah_file: Path, wiki_file: Optional[Path] = None
    ) -> Dict[str, int]:
        """
        Import data from JSON files

        Args:
            ffxiah_file: Path to ffxiah JSON file
            wiki_file: Optional path to wiki JSON file

        Returns:
            Dict with import statistics
        """
        stats = {
            "items": 0,
            "prices": 0,
            "stats": 0,
            "vendors": 0,
            "drops": 0,
            "quests": 0,
        }

        # Import ffxiah data
        with open(ffxiah_file, "r") as f:
            ffxiah_data = json.load(f)

        item = self.import_item_from_ffxiah(ffxiah_data)
        stats["items"] = 1

        # Import price history
        if "price_history" in ffxiah_data:
            stats["prices"] = self.import_price_history(
                item.item_id, ffxiah_data["price_history"]
            )

        # Import market stats
        if "stock_data" in ffxiah_data:
            self.import_market_stats(item.item_id, ffxiah_data["stock_data"])
            stats["stats"] = 1

        # Import wiki data if provided
        if wiki_file and wiki_file.exists():
            with open(wiki_file, "r") as f:
                wiki_data = json.load(f)

            stats["vendors"] = self.import_vendors_from_wiki(item.item_id, wiki_data)
            stats["drops"] = self.import_drops_from_wiki(item.item_id, wiki_data)
            stats["quests"] = self.import_quests_from_wiki(item.item_id, wiki_data)

        self.session.commit()
        return stats

    @staticmethod
    def _parse_price(price_str: str) -> int:
        """Parse price string to integer"""
        if isinstance(price_str, int):
            return price_str

        # Remove common suffixes and separators
        price_str = str(price_str).replace("Gil", "").replace("gil", "")
        price_str = price_str.replace(",", "").strip()

        try:
            return int(price_str)
        except (ValueError, AttributeError):
            return 0

    @staticmethod
    def _parse_date(date_str: Optional[str]) -> Optional[datetime]:
        """Parse date string to datetime"""
        if not date_str:
            return None

        # Try common formats
        formats = [
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d",
            "%m/%d/%Y",
            "%m/%d/%Y %H:%M:%S",
        ]

        for fmt in formats:
            try:
                return datetime.strptime(date_str, fmt)
            except (ValueError, AttributeError):
                continue

        return None

"""Cost analysis for determining optimal acquisition methods"""

from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional

from loguru import logger
from sqlalchemy.orm import Session

from ..database.models import (
    AcquisitionCost,
    CraftingRecipe,
    Item,
    MarketStats,
    MonsterDrop,
    NPCVendor,
    QuestReward,
    RecipeMaterial,
)


class AcquisitionMethod(Enum):
    """Available acquisition methods"""

    VENDOR = "vendor"
    AUCTION_HOUSE = "auction_house"
    CRAFT = "craft"
    FARM = "farm"
    QUEST = "quest"
    UNAVAILABLE = "unavailable"


@dataclass
class MethodCost:
    """Cost data for an acquisition method"""

    method: AcquisitionMethod
    cost_gil: Optional[int]
    difficulty: str  # "Easy", "Medium", "Hard", "Impossible"
    time_estimate: Optional[str]
    details: str
    available: bool = True


class CostAnalyzer:
    """Analyze and compare acquisition costs for items"""

    # Difficulty ratings for farming
    FARM_DIFFICULTY = {
        "common": "Easy",
        "uncommon": "Medium",
        "rare": "Hard",
        "very rare": "Hard",
        "extremely rare": "Impossible",
    }

    def __init__(self, session: Session):
        """
        Initialize cost analyzer

        Args:
            session: SQLAlchemy database session
        """
        self.session = session

    def analyze_item(
        self, item_id: int, server_name: Optional[str] = None
    ) -> Dict[str, MethodCost]:
        """
        Analyze all acquisition methods for an item

        Args:
            item_id: Item ID to analyze
            server_name: Optional server name for AH prices

        Returns:
            Dict mapping method names to MethodCost objects
        """
        methods = {}

        # Analyze vendor cost
        vendor_method = self._analyze_vendor(item_id)
        if vendor_method:
            methods["vendor"] = vendor_method

        # Analyze auction house cost
        ah_method = self._analyze_auction_house(item_id, server_name)
        if ah_method:
            methods["auction_house"] = ah_method

        # Analyze crafting cost
        craft_method = self._analyze_crafting(item_id, server_name)
        if craft_method:
            methods["craft"] = craft_method

        # Analyze farming difficulty
        farm_method = self._analyze_farming(item_id)
        if farm_method:
            methods["farm"] = farm_method

        # Check quest availability
        quest_method = self._analyze_quest(item_id)
        if quest_method:
            methods["quest"] = quest_method

        return methods

    def get_recommendation(
        self, item_id: int, server_name: Optional[str] = None
    ) -> MethodCost:
        """
        Get recommended acquisition method

        Args:
            item_id: Item ID
            server_name: Optional server name

        Returns:
            MethodCost: Recommended method
        """
        methods = self.analyze_item(item_id, server_name)

        if not methods:
            return MethodCost(
                method=AcquisitionMethod.UNAVAILABLE,
                cost_gil=None,
                difficulty="Impossible",
                time_estimate=None,
                details="No acquisition methods found",
                available=False,
            )

        # Filter to available methods with costs
        available = {k: v for k, v in methods.items() if v.available and v.cost_gil is not None}

        if not available:
            # If no costs available, prefer quest > vendor > farm
            if "quest" in methods:
                return methods["quest"]
            elif "vendor" in methods:
                return methods["vendor"]
            elif "farm" in methods:
                return methods["farm"]
            else:
                return list(methods.values())[0]

        # Return cheapest available method
        cheapest = min(available.values(), key=lambda x: x.cost_gil)
        return cheapest

    def calculate_savings(
        self, item_id: int, server_name: Optional[str] = None
    ) -> Dict[str, int]:
        """
        Calculate potential savings between methods

        Args:
            item_id: Item ID
            server_name: Optional server name

        Returns:
            Dict with savings information
        """
        methods = self.analyze_item(item_id, server_name)
        costs = {k: v.cost_gil for k, v in methods.items() if v.cost_gil is not None}

        if len(costs) < 2:
            return {"savings": 0, "min_cost": None, "max_cost": None}

        min_cost = min(costs.values())
        max_cost = max(costs.values())

        return {
            "savings": max_cost - min_cost,
            "min_cost": min_cost,
            "max_cost": max_cost,
            "cheapest_method": next(k for k, v in costs.items() if v == min_cost),
            "most_expensive_method": next(k for k, v in costs.items() if v == max_cost),
        }

    def save_analysis(
        self, item_id: int, server_name: str = "All"
    ) -> AcquisitionCost:
        """
        Save cost analysis to database

        Args:
            item_id: Item ID
            server_name: Server name

        Returns:
            AcquisitionCost: Saved analysis record
        """
        methods = self.analyze_item(item_id, server_name)
        recommendation = self.get_recommendation(item_id, server_name)
        savings_data = self.calculate_savings(item_id, server_name)

        # Build cost record
        cost_record = AcquisitionCost(
            item_id=item_id,
            server_name=server_name,
            vendor_cost=methods.get("vendor").cost_gil if "vendor" in methods else None,
            auction_house_cost=methods.get("auction_house").cost_gil
            if "auction_house" in methods
            else None,
            crafting_cost=methods.get("craft").cost_gil if "craft" in methods else None,
            farming_difficulty=methods.get("farm").difficulty if "farm" in methods else None,
            cheapest_method=recommendation.method.value,
            recommended_method=recommendation.method.value,
            cost_savings=savings_data.get("savings", 0),
        )

        # Check if record exists
        existing = (
            self.session.query(AcquisitionCost)
            .filter_by(item_id=item_id, server_name=server_name)
            .first()
        )

        if existing:
            # Update existing
            existing.vendor_cost = cost_record.vendor_cost
            existing.auction_house_cost = cost_record.auction_house_cost
            existing.crafting_cost = cost_record.crafting_cost
            existing.farming_difficulty = cost_record.farming_difficulty
            existing.cheapest_method = cost_record.cheapest_method
            existing.recommended_method = cost_record.recommended_method
            existing.cost_savings = cost_record.cost_savings
            self.session.flush()
            logger.debug(f"Updated cost analysis for item {item_id}")
            return existing
        else:
            # Create new
            self.session.add(cost_record)
            self.session.flush()
            logger.info(f"Created cost analysis for item {item_id}")
            return cost_record

    def _analyze_vendor(self, item_id: int) -> Optional[MethodCost]:
        """Analyze NPC vendor cost"""
        vendors = self.session.query(NPCVendor).filter_by(item_id=item_id).all()

        if not vendors:
            return None

        # Get cheapest vendor
        cheapest = min(vendors, key=lambda v: v.price)

        return MethodCost(
            method=AcquisitionMethod.VENDOR,
            cost_gil=cheapest.price,
            difficulty="Easy",
            time_estimate="< 5 minutes",
            details=f"{cheapest.npc_name} in {cheapest.zone} - {cheapest.price:,} gil",
            available=True,
        )

    def _analyze_auction_house(
        self, item_id: int, server_name: Optional[str]
    ) -> Optional[MethodCost]:
        """Analyze auction house cost"""
        query = self.session.query(MarketStats).filter_by(item_id=item_id)

        if server_name:
            query = query.filter_by(server_name=server_name)

        stats = query.all()

        if not stats:
            return None

        # Use median price from first available server if multiple
        stat = stats[0]

        if stat.median_price is None:
            return None

        # Determine availability based on stock and sales
        available = stat.current_stock > 0 or (stat.sales_per_day or 0) > 0.1
        difficulty = "Easy" if stat.current_stock > 10 else "Medium" if available else "Hard"

        return MethodCost(
            method=AcquisitionMethod.AUCTION_HOUSE,
            cost_gil=stat.median_price,
            difficulty=difficulty,
            time_estimate="< 30 minutes" if available else "Hours to days",
            details=f"Median: {stat.median_price:,} gil, Stock: {stat.current_stock}, "
            f"Sales: {stat.sales_per_day:.2f}/day",
            available=available,
        )

    def _analyze_crafting(
        self, item_id: int, server_name: Optional[str]
    ) -> Optional[MethodCost]:
        """Analyze crafting cost"""
        recipes = self.session.query(CraftingRecipe).filter_by(item_id=item_id).all()

        if not recipes:
            return None

        # Analyze first recipe (could analyze all and return cheapest)
        recipe = recipes[0]

        # Calculate material cost
        materials = (
            self.session.query(RecipeMaterial).filter_by(recipe_id=recipe.id).all()
        )

        total_cost = 0
        all_materials_priced = True

        for material in materials:
            if material.material_item_id:
                # Try to get AH price for material
                mat_stats = (
                    self.session.query(MarketStats)
                    .filter_by(item_id=material.material_item_id)
                )

                if server_name:
                    mat_stats = mat_stats.filter_by(server_name=server_name)

                mat_stat = mat_stats.first()

                if mat_stat and mat_stat.median_price:
                    total_cost += mat_stat.median_price * material.quantity
                else:
                    all_materials_priced = False
            else:
                all_materials_priced = False

        # Add crystal cost estimate (rough estimate)
        crystal_cost = 1000  # Assume 1k per crystal
        total_cost += crystal_cost

        # Determine difficulty based on skill level
        skill = recipe.skill_level or 0
        if skill < 20:
            difficulty = "Easy"
        elif skill < 50:
            difficulty = "Medium"
        else:
            difficulty = "Hard"

        return MethodCost(
            method=AcquisitionMethod.CRAFT,
            cost_gil=total_cost if all_materials_priced else None,
            difficulty=difficulty,
            time_estimate="10-30 minutes",
            details=f"{recipe.craft_type} (Level {skill}), "
            f"{len(materials)} materials"
            + (" - estimated cost" if not all_materials_priced else ""),
            available=all_materials_priced,
        )

    def _analyze_farming(self, item_id: int) -> Optional[MethodCost]:
        """Analyze farming difficulty"""
        drops = self.session.query(MonsterDrop).filter_by(item_id=item_id).all()

        if not drops:
            return None

        # Use drop with best rate
        drop = drops[0]

        # Determine difficulty from drop rate
        rate_str = (drop.drop_rate or "rare").lower()
        difficulty = "Medium"  # Default

        for key, diff in self.FARM_DIFFICULTY.items():
            if key in rate_str:
                difficulty = diff
                break

        # Try to extract percentage
        drop_pct = drop.drop_rate_percentage
        if drop_pct:
            # Calculate expected kills
            expected_kills = int(100 / float(drop_pct))
            time_estimate = f"~{expected_kills} kills"
        else:
            time_estimate = "Unknown time"

        return MethodCost(
            method=AcquisitionMethod.FARM,
            cost_gil=0,  # Farming is "free" but time-consuming
            difficulty=difficulty,
            time_estimate=time_estimate,
            details=f"Drop from {drop.monster_name} in {drop.zone or 'Unknown'} "
            f"({drop.drop_rate or 'Unknown rate'})",
            available=difficulty != "Impossible",
        )

    def _analyze_quest(self, item_id: int) -> Optional[MethodCost]:
        """Analyze quest availability"""
        quests = self.session.query(QuestReward).filter_by(item_id=item_id).all()

        if not quests:
            return None

        quest = quests[0]

        # Quest rewards are typically one-time or repeatable
        is_repeatable = "repeat" in (quest.reward_type or "").lower()

        return MethodCost(
            method=AcquisitionMethod.QUEST,
            cost_gil=0,  # Quests are free (ignoring prerequisites)
            difficulty="Medium",  # Varies widely
            time_estimate="30 minutes - 2 hours" if is_repeatable else "One-time only",
            details=f"Quest: {quest.quest_name}" + (" (Repeatable)" if is_repeatable else ""),
            available=is_repeatable,
        )

    def print_analysis(self, item_id: int, server_name: Optional[str] = None):
        """
        Print formatted cost analysis

        Args:
            item_id: Item ID
            server_name: Optional server name
        """
        # Get item name
        item = self.session.query(Item).filter_by(item_id=item_id).first()
        item_name = item.name if item else f"Item {item_id}"

        logger.info("=" * 70)
        logger.info(f"Cost Analysis: {item_name}")
        if server_name:
            logger.info(f"Server: {server_name}")
        logger.info("=" * 70)

        methods = self.analyze_item(item_id, server_name)

        if not methods:
            logger.warning("No acquisition methods found!")
            return

        # Print each method
        for method_name, method_data in methods.items():
            status = "✓" if method_data.available else "✗"
            logger.info(f"\n{status} {method_name.upper().replace('_', ' ')}")
            if method_data.cost_gil is not None:
                logger.info(f"  Cost: {method_data.cost_gil:,} gil")
            else:
                logger.info("  Cost: Not available")
            logger.info(f"  Difficulty: {method_data.difficulty}")
            logger.info(f"  Time: {method_data.time_estimate}")
            logger.info(f"  Details: {method_data.details}")

        # Print recommendation
        recommendation = self.get_recommendation(item_id, server_name)
        logger.info("\n" + "=" * 70)
        logger.info("RECOMMENDATION:")
        logger.info(
            f"  Best method: {recommendation.method.value.replace('_', ' ').title()}"
        )
        if recommendation.cost_gil is not None:
            logger.info(f"  Cost: {recommendation.cost_gil:,} gil")
        logger.info(f"  {recommendation.details}")

        # Print savings
        savings = self.calculate_savings(item_id, server_name)
        if savings["savings"] > 0:
            logger.info(f"\n  Potential savings: {savings['savings']:,} gil")
            logger.info(
                f"  (vs {savings['most_expensive_method'].replace('_', ' ')})"
            )

        logger.info("=" * 70)

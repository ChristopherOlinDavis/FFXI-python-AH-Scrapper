"""Profit analysis for identifying gil-making opportunities"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Dict, List, Optional, Tuple

from loguru import logger
from sqlalchemy import and_, desc, func
from sqlalchemy.orm import Session

from ..database.models import (
    AcquisitionCost,
    CraftingRecipe,
    Item,
    MarketStats,
    NPCVendor,
    PriceHistory,
    RecipeMaterial,
)


@dataclass
class ProfitOpportunity:
    """A profit-making opportunity"""

    item_id: int
    item_name: str
    method: str  # "craft", "vendor_flip", "market_arbitrage"

    # Profit metrics
    profit_per_unit: int
    profit_margin_pct: float
    investment_required: int

    # Sales velocity
    sales_per_day: float
    estimated_daily_profit: int
    time_to_sell_days: float

    # Difficulty/Risk
    difficulty_score: float  # 0-100 (lower is easier)
    competition_level: str  # "Low", "Medium", "High"
    risk_level: str  # "Low", "Medium", "High"

    # Details
    buy_price: int
    sell_price: int
    details: str
    effort_estimate: str


@dataclass
class CraftingOpportunity(ProfitOpportunity):
    """Crafting-specific opportunity"""

    craft_type: str
    skill_level: int
    materials: List[str]
    success_rate: float  # Estimated based on skill
    hq_bonus: Optional[int]  # Additional profit from HQ


class ProfitAnalyzer:
    """Analyze profit opportunities across all acquisition methods"""

    # Scoring weights for overall opportunity ranking
    WEIGHTS = {
        "profit_margin": 0.25,
        "daily_profit": 0.30,
        "velocity": 0.20,
        "ease": 0.15,
        "low_risk": 0.10,
    }

    # AH tax (5% on FFXI)
    AH_TAX_RATE = 0.05

    def __init__(self, session: Session):
        """
        Initialize profit analyzer

        Args:
            session: SQLAlchemy database session
        """
        self.session = session

    def find_all_opportunities(
        self,
        server_name: str,
        min_profit: int = 10000,
        min_velocity: float = 0.1,
        max_investment: Optional[int] = None,
    ) -> List[ProfitOpportunity]:
        """
        Find all profit opportunities on a server

        Args:
            server_name: Server name
            min_profit: Minimum profit per unit (gil)
            min_velocity: Minimum sales per day
            max_investment: Maximum investment allowed (gil)

        Returns:
            List of ProfitOpportunity objects, sorted by score
        """
        opportunities = []

        logger.info(f"Searching for profit opportunities on {server_name}...")

        # Find crafting opportunities
        crafting_ops = self.find_crafting_profits(
            server_name, min_profit, min_velocity, max_investment
        )
        opportunities.extend(crafting_ops)

        # Find vendor flip opportunities
        vendor_ops = self.find_vendor_flips(
            server_name, min_profit, min_velocity, max_investment
        )
        opportunities.extend(vendor_ops)

        # Find market arbitrage (buy low, sell high timing)
        # arbitrage_ops = self.find_market_arbitrage(server_name, min_profit, min_velocity)
        # opportunities.extend(arbitrage_ops)

        # Score and sort opportunities
        scored = [(op, self._calculate_opportunity_score(op)) for op in opportunities]
        scored.sort(key=lambda x: x[1], reverse=True)

        logger.info(f"Found {len(opportunities)} opportunities")
        return [op for op, score in scored]

    def find_crafting_profits(
        self,
        server_name: str,
        min_profit: int = 10000,
        min_velocity: float = 0.1,
        max_investment: Optional[int] = None,
    ) -> List[CraftingOpportunity]:
        """
        Find profitable crafting opportunities

        Args:
            server_name: Server name
            min_profit: Minimum profit per unit
            min_velocity: Minimum sales velocity
            max_investment: Maximum investment

        Returns:
            List of CraftingOpportunity objects
        """
        opportunities = []

        # Get all items with recipes
        recipes = self.session.query(CraftingRecipe).all()

        for recipe in recipes:
            # Get market stats for crafted item
            item_stats = (
                self.session.query(MarketStats)
                .filter_by(item_id=recipe.item_id, server_name=server_name)
                .first()
            )

            if not item_stats or item_stats.median_price is None:
                continue

            # Check velocity
            if (item_stats.sales_per_day or 0) < min_velocity:
                continue

            # Calculate material cost
            material_cost = self._calculate_recipe_cost(recipe.id, server_name)

            if material_cost is None:
                continue

            # Add crystal cost (rough estimate)
            crystal_cost = 1000
            total_cost = material_cost + crystal_cost

            if max_investment and total_cost > max_investment:
                continue

            # Calculate sell price after AH tax
            sell_price = item_stats.median_price
            sell_price_after_tax = int(sell_price * (1 - self.AH_TAX_RATE))

            # Calculate profit
            profit = sell_price_after_tax - total_cost

            if profit < min_profit:
                continue

            # Get item details
            item = self.session.query(Item).filter_by(item_id=recipe.item_id).first()
            if not item:
                continue

            # Estimate success rate based on skill
            success_rate = self._estimate_craft_success_rate(recipe.skill_level or 0)

            # Adjust profit for success rate
            expected_profit = int(profit * success_rate)

            # Calculate metrics
            profit_margin = (profit / total_cost * 100) if total_cost > 0 else 0
            daily_profit = int(expected_profit * (item_stats.sales_per_day or 0))

            # Difficulty scoring
            difficulty = self._calculate_craft_difficulty(recipe, item_stats)

            # Competition level
            competition = self._assess_competition(item_stats)

            # Risk assessment
            risk = self._assess_risk(item_stats, profit_margin)

            # Get materials list
            materials = self._get_material_names(recipe.id)

            # Time to sell estimate
            time_to_sell = (
                1.0 / item_stats.sales_per_day
                if item_stats.sales_per_day and item_stats.sales_per_day > 0
                else 999
            )

            opportunity = CraftingOpportunity(
                item_id=recipe.item_id,
                item_name=item.name,
                method="craft",
                profit_per_unit=expected_profit,
                profit_margin_pct=profit_margin,
                investment_required=total_cost,
                sales_per_day=item_stats.sales_per_day or 0,
                estimated_daily_profit=daily_profit,
                time_to_sell_days=time_to_sell,
                difficulty_score=difficulty,
                competition_level=competition,
                risk_level=risk,
                buy_price=total_cost,
                sell_price=sell_price_after_tax,
                details=f"{recipe.craft_type} (Lv{recipe.skill_level}), "
                f"{len(materials)} materials",
                effort_estimate=self._estimate_craft_effort(recipe.skill_level or 0),
                craft_type=recipe.craft_type,
                skill_level=recipe.skill_level or 0,
                materials=materials,
                success_rate=success_rate,
                hq_bonus=None,  # Could calculate HQ market price difference
            )

            opportunities.append(opportunity)

        logger.info(f"Found {len(opportunities)} crafting opportunities")
        return opportunities

    def find_vendor_flips(
        self,
        server_name: str,
        min_profit: int = 5000,
        min_velocity: float = 0.1,
        max_investment: Optional[int] = None,
    ) -> List[ProfitOpportunity]:
        """
        Find profitable vendor → AH flips

        Args:
            server_name: Server name
            min_profit: Minimum profit per unit
            min_velocity: Minimum sales velocity
            max_investment: Maximum investment

        Returns:
            List of ProfitOpportunity objects
        """
        opportunities = []

        # Get all vendor items
        vendors = self.session.query(NPCVendor).all()

        for vendor in vendors:
            # Get market stats
            item_stats = (
                self.session.query(MarketStats)
                .filter_by(item_id=vendor.item_id, server_name=server_name)
                .first()
            )

            if not item_stats or item_stats.median_price is None:
                continue

            # Check velocity
            if (item_stats.sales_per_day or 0) < min_velocity:
                continue

            # Check investment
            if max_investment and vendor.price > max_investment:
                continue

            # Calculate profit
            sell_price_after_tax = int(
                item_stats.median_price * (1 - self.AH_TAX_RATE)
            )
            profit = sell_price_after_tax - vendor.price

            if profit < min_profit:
                continue

            # Get item
            item = self.session.query(Item).filter_by(item_id=vendor.item_id).first()
            if not item:
                continue

            # Calculate metrics
            profit_margin = (profit / vendor.price * 100) if vendor.price > 0 else 0
            daily_profit = int(profit * (item_stats.sales_per_day or 0))

            # Difficulty is low for vendor flips (just need to travel)
            difficulty = 10.0  # Very easy

            # Competition
            competition = self._assess_competition(item_stats)

            # Risk is low (vendor price is fixed)
            risk = "Low"

            # Time to sell
            time_to_sell = (
                1.0 / item_stats.sales_per_day
                if item_stats.sales_per_day and item_stats.sales_per_day > 0
                else 999
            )

            opportunity = ProfitOpportunity(
                item_id=vendor.item_id,
                item_name=item.name,
                method="vendor_flip",
                profit_per_unit=profit,
                profit_margin_pct=profit_margin,
                investment_required=vendor.price,
                sales_per_day=item_stats.sales_per_day or 0,
                estimated_daily_profit=daily_profit,
                time_to_sell_days=time_to_sell,
                difficulty_score=difficulty,
                competition_level=competition,
                risk_level=risk,
                buy_price=vendor.price,
                sell_price=sell_price_after_tax,
                details=f"Buy from {vendor.npc_name} in {vendor.zone}",
                effort_estimate="< 10 minutes (travel + AH)",
            )

            opportunities.append(opportunity)

        logger.info(f"Found {len(opportunities)} vendor flip opportunities")
        return opportunities

    def get_top_opportunities(
        self, server_name: str, limit: int = 10, method_filter: Optional[str] = None
    ) -> List[ProfitOpportunity]:
        """
        Get top profit opportunities

        Args:
            server_name: Server name
            limit: Number of opportunities to return
            method_filter: Optional filter ("craft", "vendor_flip", etc.)

        Returns:
            Top opportunities sorted by overall score
        """
        opportunities = self.find_all_opportunities(server_name)

        if method_filter:
            opportunities = [op for op in opportunities if op.method == method_filter]

        return opportunities[:limit]

    def print_opportunity_report(
        self, server_name: str, limit: int = 10, method_filter: Optional[str] = None
    ):
        """
        Print formatted profit opportunity report

        Args:
            server_name: Server name
            limit: Number of opportunities to show
            method_filter: Optional method filter
        """
        opportunities = self.get_top_opportunities(server_name, limit, method_filter)

        logger.info("=" * 80)
        logger.info(f"💰 PROFIT OPPORTUNITIES - {server_name}")
        if method_filter:
            logger.info(f"Method: {method_filter}")
        logger.info("=" * 80)

        if not opportunities:
            logger.warning("No opportunities found with current criteria")
            return

        for idx, op in enumerate(opportunities, 1):
            logger.info(f"\n#{idx}. {op.item_name}")
            logger.info(f"  Method: {op.method.replace('_', ' ').title()}")
            logger.info(f"  Profit: {op.profit_per_unit:,} gil/unit ({op.profit_margin_pct:.1f}%)")
            logger.info(f"  Investment: {op.investment_required:,} gil")
            logger.info(f"  Sales velocity: {op.sales_per_day:.2f}/day")
            logger.info(f"  Est. daily profit: {op.estimated_daily_profit:,} gil")
            logger.info(f"  Time to sell: {op.time_to_sell_days:.1f} days")
            logger.info(f"  Competition: {op.competition_level}")
            logger.info(f"  Risk: {op.risk_level}")
            logger.info(f"  Effort: {op.effort_estimate}")
            logger.info(f"  Details: {op.details}")

            if isinstance(op, CraftingOpportunity):
                logger.info(f"  Materials: {', '.join(op.materials[:3])}" +
                           (f" + {len(op.materials)-3} more" if len(op.materials) > 3 else ""))
                logger.info(f"  Success rate: {op.success_rate*100:.0f}%")

        logger.info("\n" + "=" * 80)

    def _calculate_recipe_cost(
        self, recipe_id: int, server_name: str
    ) -> Optional[int]:
        """Calculate total material cost for a recipe"""
        materials = (
            self.session.query(RecipeMaterial).filter_by(recipe_id=recipe_id).all()
        )

        if not materials:
            return None

        total_cost = 0
        for material in materials:
            if not material.material_item_id:
                return None  # Can't price unnamed materials

            # Get market stats for material
            mat_stats = (
                self.session.query(MarketStats)
                .filter_by(item_id=material.material_item_id, server_name=server_name)
                .first()
            )

            if not mat_stats or mat_stats.median_price is None:
                # Try vendor price as fallback
                vendor = (
                    self.session.query(NPCVendor)
                    .filter_by(item_id=material.material_item_id)
                    .order_by(NPCVendor.price)
                    .first()
                )

                if vendor:
                    total_cost += vendor.price * material.quantity
                else:
                    return None  # Can't price this material

            else:
                total_cost += mat_stats.median_price * material.quantity

        return total_cost

    def _calculate_opportunity_score(self, opportunity: ProfitOpportunity) -> float:
        """Calculate overall opportunity score (0-100)"""
        # Normalize metrics to 0-100 scale
        profit_margin_score = min(opportunity.profit_margin_pct * 2, 100)

        daily_profit_score = min(opportunity.estimated_daily_profit / 1000, 100)

        velocity_score = min(opportunity.sales_per_day * 20, 100)

        ease_score = 100 - opportunity.difficulty_score

        # Risk scoring
        risk_scores = {"Low": 100, "Medium": 50, "High": 0}
        risk_score = risk_scores.get(opportunity.risk_level, 50)

        # Weighted sum
        total_score = (
            profit_margin_score * self.WEIGHTS["profit_margin"]
            + daily_profit_score * self.WEIGHTS["daily_profit"]
            + velocity_score * self.WEIGHTS["velocity"]
            + ease_score * self.WEIGHTS["ease"]
            + risk_score * self.WEIGHTS["low_risk"]
        )

        return total_score

    def _estimate_craft_success_rate(self, skill_level: int) -> float:
        """Estimate crafting success rate based on skill level"""
        # Simplified model - in reality depends on recipe cap
        if skill_level == 0:
            return 0.90  # Unknown, assume decent
        elif skill_level < 20:
            return 0.95
        elif skill_level < 50:
            return 0.85
        elif skill_level < 80:
            return 0.75
        else:
            return 0.65

    def _calculate_craft_difficulty(
        self, recipe: CraftingRecipe, stats: MarketStats
    ) -> float:
        """Calculate crafting difficulty score (0-100)"""
        difficulty = 0

        # Skill level component
        skill_level = recipe.skill_level or 0
        difficulty += min(skill_level, 100) * 0.4

        # Material complexity
        material_count = (
            self.session.query(RecipeMaterial)
            .filter_by(recipe_id=recipe.id)
            .count()
        )
        difficulty += min(material_count * 5, 40)

        # Stock availability (harder if materials are rare)
        if stats.current_stock < 5:
            difficulty += 20

        return min(difficulty, 100)

    def _assess_competition(self, stats: MarketStats) -> str:
        """Assess competition level based on stock and sales"""
        stock = stats.current_stock or 0
        sales = stats.sales_per_day or 0

        if sales == 0:
            return "Unknown"

        # Stock to sales ratio
        ratio = stock / sales if sales > 0 else 0

        if ratio < 1:
            return "High"  # Selling faster than restocking
        elif ratio < 5:
            return "Medium"
        else:
            return "Low"  # Lots of stock, slow sales

    def _assess_risk(self, stats: MarketStats, profit_margin: float) -> str:
        """Assess investment risk"""
        # High stock + low sales = risky
        stock = stats.current_stock or 0
        sales = stats.sales_per_day or 0

        if stock > 50 and sales < 0.5:
            return "High"

        # High profit margins are riskier (might not sell)
        if profit_margin > 100:
            return "Medium"

        return "Low"

    def _get_material_names(self, recipe_id: int) -> List[str]:
        """Get list of material names for a recipe"""
        materials = (
            self.session.query(RecipeMaterial).filter_by(recipe_id=recipe_id).all()
        )

        names = []
        for mat in materials:
            if mat.material_item_id:
                item = (
                    self.session.query(Item)
                    .filter_by(item_id=mat.material_item_id)
                    .first()
                )
                if item:
                    names.append(f"{mat.quantity}x {item.name}")
            elif mat.material_name:
                names.append(f"{mat.quantity}x {mat.material_name}")

        return names

    def _estimate_craft_effort(self, skill_level: int) -> str:
        """Estimate time/effort required"""
        if skill_level < 20:
            return "10-15 minutes (easy craft)"
        elif skill_level < 50:
            return "20-30 minutes (moderate craft)"
        else:
            return "30-60 minutes (advanced craft)"

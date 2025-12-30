"""SQLAlchemy models for FFXI AH Scraper database"""

from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

Base = declarative_base()


class Item(Base):
    """Master item catalog"""

    __tablename__ = "items"

    item_id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False, unique=True)
    category = Column(String(100))
    description = Column(Text)
    stack_size = Column(Integer, default=1)

    # External references
    ffxiah_url = Column(String(500))
    bg_wiki_url = Column(String(500))
    ffxiclopedia_url = Column(String(500))
    ffxidb_url = Column(String(500))

    # Metadata
    first_scraped_at = Column(DateTime(timezone=True), default=func.now())
    last_updated_at = Column(DateTime(timezone=True), default=func.now(), onupdate=func.now())

    # Relationships
    price_history = relationship("PriceHistory", back_populates="item", cascade="all, delete-orphan")
    market_stats = relationship("MarketStats", back_populates="item", cascade="all, delete-orphan")
    vendors = relationship("NPCVendor", back_populates="item", cascade="all, delete-orphan")
    drops = relationship("MonsterDrop", back_populates="item", cascade="all, delete-orphan")
    quests = relationship("QuestReward", back_populates="item", cascade="all, delete-orphan")
    recipes = relationship("CraftingRecipe", back_populates="item", cascade="all, delete-orphan")
    acquisition_costs = relationship("AcquisitionCost", back_populates="item", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Item(id={self.item_id}, name='{self.name}')>"


class PriceHistory(Base):
    """Time series price data"""

    __tablename__ = "price_history"

    id = Column(Integer, primary_key=True)
    item_id = Column(Integer, ForeignKey("items.item_id", ondelete="CASCADE"), nullable=False)
    server_name = Column(String(50), nullable=False)

    # Price data
    sale_price = Column(Integer, nullable=False)
    buyer_name = Column(String(50))
    seller_name = Column(String(50))
    quantity = Column(Integer, default=1)

    # Timestamp
    sale_date = Column(DateTime(timezone=True), nullable=False)
    scraped_at = Column(DateTime(timezone=True), default=func.now())

    # Relationships
    item = relationship("Item", back_populates="price_history")

    def __repr__(self):
        return f"<PriceHistory(item_id={self.item_id}, server={self.server_name}, price={self.sale_price})>"


class MarketStats(Base):
    """Current market statistics per server"""

    __tablename__ = "market_stats"

    id = Column(Integer, primary_key=True)
    item_id = Column(Integer, ForeignKey("items.item_id", ondelete="CASCADE"), nullable=False)
    server_name = Column(String(50), nullable=False)

    # Stock data
    current_stock = Column(Integer, default=0)
    median_price = Column(Integer)
    min_price = Column(Integer)
    max_price = Column(Integer)
    average_price = Column(Integer)
    last_sale_price = Column(Integer)

    # Sales metrics
    sales_rate = Column(String(20))
    sales_per_day = Column(Numeric(10, 3))

    # Timestamp
    updated_at = Column(DateTime(timezone=True), default=func.now(), onupdate=func.now())

    # Relationships
    item = relationship("Item", back_populates="market_stats")

    def __repr__(self):
        return f"<MarketStats(item_id={self.item_id}, server={self.server_name}, median={self.median_price})>"


class NPCVendor(Base):
    """NPC vendor information"""

    __tablename__ = "npc_vendors"

    id = Column(Integer, primary_key=True)
    item_id = Column(Integer, ForeignKey("items.item_id", ondelete="CASCADE"), nullable=False)

    # Vendor info
    npc_name = Column(String(100), nullable=False)
    zone = Column(String(100), nullable=False)
    location = Column(String(100))
    price = Column(Integer, nullable=False)

    # Metadata
    wiki_source = Column(String(50))
    verified = Column(Boolean, default=False)
    last_verified_at = Column(DateTime(timezone=True))
    added_at = Column(DateTime(timezone=True), default=func.now())

    # Relationships
    item = relationship("Item", back_populates="vendors")

    def __repr__(self):
        return f"<NPCVendor(npc='{self.npc_name}', zone='{self.zone}', price={self.price})>"


class MonsterDrop(Base):
    """Monster drop information"""

    __tablename__ = "monster_drops"

    id = Column(Integer, primary_key=True)
    item_id = Column(Integer, ForeignKey("items.item_id", ondelete="CASCADE"), nullable=False)

    # Monster info
    monster_name = Column(String(100), nullable=False)
    zone = Column(String(100))
    drop_rate = Column(String(50))
    drop_rate_percentage = Column(Numeric(5, 2))

    # Metadata
    wiki_source = Column(String(50))
    verified = Column(Boolean, default=False)
    last_verified_at = Column(DateTime(timezone=True))
    added_at = Column(DateTime(timezone=True), default=func.now())

    # Relationships
    item = relationship("Item", back_populates="drops")

    def __repr__(self):
        return f"<MonsterDrop(monster='{self.monster_name}', zone='{self.zone}')>"


class QuestReward(Base):
    """Quest reward information"""

    __tablename__ = "quest_rewards"

    id = Column(Integer, primary_key=True)
    item_id = Column(Integer, ForeignKey("items.item_id", ondelete="CASCADE"), nullable=False)

    # Quest info
    quest_name = Column(String(200), nullable=False)
    quest_type = Column(String(50))
    zone = Column(String(100))
    reward_type = Column(String(50))

    # Metadata
    wiki_source = Column(String(50))
    verified = Column(Boolean, default=False)
    last_verified_at = Column(DateTime(timezone=True))
    added_at = Column(DateTime(timezone=True), default=func.now())

    # Relationships
    item = relationship("Item", back_populates="quests")

    def __repr__(self):
        return f"<QuestReward(quest='{self.quest_name}', type='{self.quest_type}')>"


class CraftingRecipe(Base):
    """Crafting recipe information"""

    __tablename__ = "crafting_recipes"

    id = Column(Integer, primary_key=True)
    item_id = Column(Integer, ForeignKey("items.item_id", ondelete="CASCADE"), nullable=False)

    # Craft info
    craft_type = Column(String(50), nullable=False)
    skill_level = Column(Integer)
    crystal = Column(String(50))
    yield_quantity = Column(Integer, default=1)
    hq_item_id = Column(Integer, ForeignKey("items.item_id"))

    # Metadata
    wiki_source = Column(String(50))
    verified = Column(Boolean, default=False)
    last_verified_at = Column(DateTime(timezone=True))
    added_at = Column(DateTime(timezone=True), default=func.now())

    # Relationships
    item = relationship("Item", back_populates="recipes", foreign_keys=[item_id])
    materials = relationship("RecipeMaterial", back_populates="recipe", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<CraftingRecipe(craft='{self.craft_type}', skill={self.skill_level})>"


class RecipeMaterial(Base):
    """Recipe materials (ingredients)"""

    __tablename__ = "recipe_materials"

    id = Column(Integer, primary_key=True)
    recipe_id = Column(Integer, ForeignKey("crafting_recipes.id", ondelete="CASCADE"), nullable=False)
    material_item_id = Column(Integer, ForeignKey("items.item_id"))
    material_name = Column(String(255))
    quantity = Column(Integer, nullable=False, default=1)

    # Relationships
    recipe = relationship("CraftingRecipe", back_populates="materials")
    material_item = relationship("Item", foreign_keys=[material_item_id])

    def __repr__(self):
        return f"<RecipeMaterial(material='{self.material_name}', qty={self.quantity})>"


class AcquisitionCost(Base):
    """Cost comparison analysis"""

    __tablename__ = "acquisition_costs"

    id = Column(Integer, primary_key=True)
    item_id = Column(Integer, ForeignKey("items.item_id", ondelete="CASCADE"), nullable=False)
    server_name = Column(String(50))

    # Method costs
    vendor_cost = Column(Integer)
    auction_house_cost = Column(Integer)
    crafting_cost = Column(Integer)
    farming_difficulty = Column(String(20))

    # Recommendation
    cheapest_method = Column(String(50))
    recommended_method = Column(String(50))
    cost_savings = Column(Integer)

    # Metadata
    calculated_at = Column(DateTime(timezone=True), default=func.now())

    # Relationships
    item = relationship("Item", back_populates="acquisition_costs")

    def __repr__(self):
        return f"<AcquisitionCost(item_id={self.item_id}, method='{self.cheapest_method}')>"


class ScrapeHistory(Base):
    """Scraping activity log"""

    __tablename__ = "scrape_history"

    id = Column(Integer, primary_key=True)
    scrape_type = Column(String(50), nullable=False)
    item_id = Column(Integer, ForeignKey("items.item_id"))
    url = Column(String(500), nullable=False)

    # Status
    status = Column(String(20), nullable=False)
    error_message = Column(Text)
    http_status = Column(Integer)

    # Metrics
    response_time_ms = Column(Integer)
    content_size_bytes = Column(Integer)

    # Timestamp
    scraped_at = Column(DateTime(timezone=True), default=func.now())

    def __repr__(self):
        return f"<ScrapeHistory(type='{self.scrape_type}', status='{self.status}')>"


class PriceAlert(Base):
    """Price change alerts"""

    __tablename__ = "price_alerts"

    id = Column(Integer, primary_key=True)
    item_id = Column(Integer, ForeignKey("items.item_id", ondelete="CASCADE"), nullable=False)
    server_name = Column(String(50), nullable=False)

    # Change data
    old_median_price = Column(Integer, nullable=False)
    new_median_price = Column(Integer, nullable=False)
    price_change_pct = Column(Numeric(10, 2))
    change_type = Column(String(20))

    # Timestamp
    detected_at = Column(DateTime(timezone=True), default=func.now())

    def __repr__(self):
        return f"<PriceAlert(item_id={self.item_id}, change={self.price_change_pct}%)>"


class Server(Base):
    """Server list"""

    __tablename__ = "servers"

    id = Column(Integer, primary_key=True)
    server_name = Column(String(50), nullable=False, unique=True)
    is_active = Column(Boolean, default=True)
    region = Column(String(20))
    added_at = Column(DateTime(timezone=True), default=func.now())

    def __repr__(self):
        return f"<Server(name='{self.server_name}', region='{self.region}')>"

-- FFXI Auction House Database Schema
-- PostgreSQL 12+

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============================================================================
-- CORE TABLES
-- ============================================================================

-- Items table - Master item catalog
CREATE TABLE items (
    item_id INTEGER PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    category VARCHAR(100),
    description TEXT,
    stack_size INTEGER DEFAULT 1,

    -- External references
    ffxiah_url VARCHAR(500),
    bg_wiki_url VARCHAR(500),
    ffxiclopedia_url VARCHAR(500),
    ffxidb_url VARCHAR(500),

    -- Metadata
    first_scraped_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    CONSTRAINT unique_item_name UNIQUE (name)
);

CREATE INDEX idx_items_name ON items(name);
CREATE INDEX idx_items_category ON items(category);

-- ============================================================================
-- PRICE DATA
-- ============================================================================

-- Price history - Time series data for market prices
CREATE TABLE price_history (
    id SERIAL PRIMARY KEY,
    item_id INTEGER NOT NULL REFERENCES items(item_id) ON DELETE CASCADE,
    server_name VARCHAR(50) NOT NULL,

    -- Price data
    sale_price INTEGER NOT NULL,
    buyer_name VARCHAR(50),
    seller_name VARCHAR(50),
    quantity INTEGER DEFAULT 1,

    -- Timestamp
    sale_date TIMESTAMP WITH TIME ZONE NOT NULL,
    scraped_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    CONSTRAINT fk_price_item FOREIGN KEY (item_id) REFERENCES items(item_id)
);

CREATE INDEX idx_price_history_item ON price_history(item_id);
CREATE INDEX idx_price_history_server ON price_history(server_name);
CREATE INDEX idx_price_history_date ON price_history(sale_date DESC);
CREATE INDEX idx_price_history_item_server_date ON price_history(item_id, server_name, sale_date DESC);

-- Current market statistics - Latest aggregated data per server
CREATE TABLE market_stats (
    id SERIAL PRIMARY KEY,
    item_id INTEGER NOT NULL REFERENCES items(item_id) ON DELETE CASCADE,
    server_name VARCHAR(50) NOT NULL,

    -- Stock data
    current_stock INTEGER DEFAULT 0,
    median_price INTEGER,
    min_price INTEGER,
    max_price INTEGER,
    average_price INTEGER,
    last_sale_price INTEGER,

    -- Sales metrics
    sales_rate VARCHAR(20), -- "Fast", "Medium", "Slow"
    sales_per_day DECIMAL(10, 3),

    -- Timestamp
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    CONSTRAINT unique_market_stat UNIQUE (item_id, server_name),
    CONSTRAINT fk_market_item FOREIGN KEY (item_id) REFERENCES items(item_id)
);

CREATE INDEX idx_market_stats_item ON market_stats(item_id);
CREATE INDEX idx_market_stats_server ON market_stats(server_name);
CREATE INDEX idx_market_stats_updated ON market_stats(updated_at DESC);

-- ============================================================================
-- ACQUISITION METHODS
-- ============================================================================

-- NPC Vendors
CREATE TABLE npc_vendors (
    id SERIAL PRIMARY KEY,
    item_id INTEGER NOT NULL REFERENCES items(item_id) ON DELETE CASCADE,

    -- Vendor info
    npc_name VARCHAR(100) NOT NULL,
    zone VARCHAR(100) NOT NULL,
    location VARCHAR(100), -- e.g., "(J-8)"
    price INTEGER NOT NULL,

    -- Metadata
    wiki_source VARCHAR(50), -- "bg_wiki", "ffxiclopedia"
    verified BOOLEAN DEFAULT FALSE,
    last_verified_at TIMESTAMP WITH TIME ZONE,
    added_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    CONSTRAINT fk_vendor_item FOREIGN KEY (item_id) REFERENCES items(item_id)
);

CREATE INDEX idx_vendors_item ON npc_vendors(item_id);
CREATE INDEX idx_vendors_npc ON npc_vendors(npc_name);
CREATE INDEX idx_vendors_zone ON npc_vendors(zone);

-- Monster Drops
CREATE TABLE monster_drops (
    id SERIAL PRIMARY KEY,
    item_id INTEGER NOT NULL REFERENCES items(item_id) ON DELETE CASCADE,

    -- Monster info
    monster_name VARCHAR(100) NOT NULL,
    zone VARCHAR(100),
    drop_rate VARCHAR(50), -- "Common", "Rare", "10%", etc.
    drop_rate_percentage DECIMAL(5, 2), -- Normalized percentage if available

    -- Metadata
    wiki_source VARCHAR(50),
    verified BOOLEAN DEFAULT FALSE,
    last_verified_at TIMESTAMP WITH TIME ZONE,
    added_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    CONSTRAINT fk_drop_item FOREIGN KEY (item_id) REFERENCES items(item_id)
);

CREATE INDEX idx_drops_item ON monster_drops(item_id);
CREATE INDEX idx_drops_monster ON monster_drops(monster_name);
CREATE INDEX idx_drops_zone ON monster_drops(zone);

-- Quest Rewards
CREATE TABLE quest_rewards (
    id SERIAL PRIMARY KEY,
    item_id INTEGER NOT NULL REFERENCES items(item_id) ON DELETE CASCADE,

    -- Quest info
    quest_name VARCHAR(200) NOT NULL,
    quest_type VARCHAR(50), -- "Quest", "Mission", "BCNM", etc.
    zone VARCHAR(100),
    reward_type VARCHAR(50), -- "Guaranteed", "Optional", "Repeatable"

    -- Metadata
    wiki_source VARCHAR(50),
    verified BOOLEAN DEFAULT FALSE,
    last_verified_at TIMESTAMP WITH TIME ZONE,
    added_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    CONSTRAINT fk_quest_item FOREIGN KEY (item_id) REFERENCES items(item_id)
);

CREATE INDEX idx_quests_item ON quest_rewards(item_id);
CREATE INDEX idx_quests_name ON quest_rewards(quest_name);
CREATE INDEX idx_quests_type ON quest_rewards(quest_type);

-- Crafting Recipes
CREATE TABLE crafting_recipes (
    id SERIAL PRIMARY KEY,
    item_id INTEGER NOT NULL REFERENCES items(item_id) ON DELETE CASCADE,

    -- Craft info
    craft_type VARCHAR(50) NOT NULL, -- "Goldsmithing", "Alchemy", etc.
    skill_level INTEGER,
    crystal VARCHAR(50),
    yield_quantity INTEGER DEFAULT 1,
    hq_item_id INTEGER REFERENCES items(item_id), -- High Quality result

    -- Metadata
    wiki_source VARCHAR(50),
    verified BOOLEAN DEFAULT FALSE,
    last_verified_at TIMESTAMP WITH TIME ZONE,
    added_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    CONSTRAINT fk_recipe_item FOREIGN KEY (item_id) REFERENCES items(item_id)
);

CREATE INDEX idx_recipes_item ON crafting_recipes(item_id);
CREATE INDEX idx_recipes_craft_type ON crafting_recipes(craft_type);
CREATE INDEX idx_recipes_skill ON crafting_recipes(skill_level);

-- Recipe Materials (many-to-many with recipes)
CREATE TABLE recipe_materials (
    id SERIAL PRIMARY KEY,
    recipe_id INTEGER NOT NULL REFERENCES crafting_recipes(id) ON DELETE CASCADE,
    material_item_id INTEGER REFERENCES items(item_id),
    material_name VARCHAR(255), -- In case item not in DB yet
    quantity INTEGER NOT NULL DEFAULT 1,

    CONSTRAINT fk_material_recipe FOREIGN KEY (recipe_id) REFERENCES crafting_recipes(id)
);

CREATE INDEX idx_materials_recipe ON recipe_materials(recipe_id);
CREATE INDEX idx_materials_item ON recipe_materials(material_item_id);

-- ============================================================================
-- COST ANALYSIS
-- ============================================================================

-- Cost comparison - Calculated best acquisition methods
CREATE TABLE acquisition_costs (
    id SERIAL PRIMARY KEY,
    item_id INTEGER NOT NULL REFERENCES items(item_id) ON DELETE CASCADE,
    server_name VARCHAR(50),

    -- Method costs (in gil)
    vendor_cost INTEGER,
    auction_house_cost INTEGER, -- Current market median
    crafting_cost INTEGER, -- Estimated material cost
    farming_difficulty VARCHAR(20), -- "Easy", "Medium", "Hard", "Impossible"

    -- Recommendation
    cheapest_method VARCHAR(50), -- "vendor", "auction_house", "craft", "farm", "quest"
    recommended_method VARCHAR(50),
    cost_savings INTEGER, -- Difference between cheapest and most expensive

    -- Metadata
    calculated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    CONSTRAINT unique_acquisition_cost UNIQUE (item_id, server_name),
    CONSTRAINT fk_cost_item FOREIGN KEY (item_id) REFERENCES items(item_id)
);

CREATE INDEX idx_costs_item ON acquisition_costs(item_id);
CREATE INDEX idx_costs_server ON acquisition_costs(server_name);
CREATE INDEX idx_costs_method ON acquisition_costs(cheapest_method);

-- ============================================================================
-- TRACKING & METADATA
-- ============================================================================

-- Scrape history - Track scraping activity
CREATE TABLE scrape_history (
    id SERIAL PRIMARY KEY,
    scrape_type VARCHAR(50) NOT NULL, -- "ffxiah", "bg_wiki", "ffxiclopedia"
    item_id INTEGER REFERENCES items(item_id),
    url VARCHAR(500) NOT NULL,

    -- Status
    status VARCHAR(20) NOT NULL, -- "success", "failed", "partial"
    error_message TEXT,
    http_status INTEGER,

    -- Metrics
    response_time_ms INTEGER,
    content_size_bytes INTEGER,

    -- Timestamp
    scraped_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_scrape_history_type ON scrape_history(scrape_type);
CREATE INDEX idx_scrape_history_item ON scrape_history(item_id);
CREATE INDEX idx_scrape_history_date ON scrape_history(scraped_at DESC);
CREATE INDEX idx_scrape_history_status ON scrape_history(status);

-- Price change alerts - Track significant price movements
CREATE TABLE price_alerts (
    id SERIAL PRIMARY KEY,
    item_id INTEGER NOT NULL REFERENCES items(item_id) ON DELETE CASCADE,
    server_name VARCHAR(50) NOT NULL,

    -- Change data
    old_median_price INTEGER NOT NULL,
    new_median_price INTEGER NOT NULL,
    price_change_pct DECIMAL(10, 2),
    change_type VARCHAR(20), -- "spike", "drop", "steady"

    -- Timestamp
    detected_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    CONSTRAINT fk_alert_item FOREIGN KEY (item_id) REFERENCES items(item_id)
);

CREATE INDEX idx_alerts_item ON price_alerts(item_id);
CREATE INDEX idx_alerts_server ON price_alerts(server_name);
CREATE INDEX idx_alerts_detected ON price_alerts(detected_at DESC);

-- ============================================================================
-- VIEWS FOR COMMON QUERIES
-- ============================================================================

-- View: Latest prices per server
CREATE VIEW v_latest_prices AS
SELECT
    i.item_id,
    i.name AS item_name,
    ms.server_name,
    ms.median_price,
    ms.current_stock,
    ms.sales_per_day,
    ms.updated_at
FROM items i
JOIN market_stats ms ON i.item_id = ms.item_id
ORDER BY ms.updated_at DESC;

-- View: Best acquisition method per item
CREATE VIEW v_best_acquisition AS
SELECT
    i.item_id,
    i.name AS item_name,
    ac.server_name,
    ac.cheapest_method,
    ac.vendor_cost,
    ac.auction_house_cost,
    ac.crafting_cost,
    ac.cost_savings,
    ac.calculated_at
FROM items i
JOIN acquisition_costs ac ON i.item_id = ac.item_id
WHERE ac.cheapest_method IS NOT NULL
ORDER BY ac.cost_savings DESC;

-- View: Items with multiple acquisition methods
CREATE VIEW v_item_acquisition_summary AS
SELECT
    i.item_id,
    i.name AS item_name,
    COUNT(DISTINCT v.id) AS vendor_count,
    COUNT(DISTINCT md.id) AS drop_count,
    COUNT(DISTINCT qr.id) AS quest_count,
    COUNT(DISTINCT cr.id) AS recipe_count,
    MIN(v.price) AS min_vendor_price
FROM items i
LEFT JOIN npc_vendors v ON i.item_id = v.item_id
LEFT JOIN monster_drops md ON i.item_id = md.item_id
LEFT JOIN quest_rewards qr ON i.item_id = qr.item_id
LEFT JOIN crafting_recipes cr ON i.item_id = cr.item_id
GROUP BY i.item_id, i.name;

-- ============================================================================
-- FUNCTIONS
-- ============================================================================

-- Function to update last_updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.last_updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Trigger for items table
CREATE TRIGGER update_items_updated_at BEFORE UPDATE ON items
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Function to calculate price change percentage
CREATE OR REPLACE FUNCTION calculate_price_change(old_price INTEGER, new_price INTEGER)
RETURNS DECIMAL(10, 2) AS $$
BEGIN
    IF old_price = 0 THEN
        RETURN 0;
    END IF;
    RETURN ((new_price - old_price)::DECIMAL / old_price) * 100;
END;
$$ LANGUAGE plpgsql IMMUTABLE;

-- ============================================================================
-- INITIAL DATA
-- ============================================================================

-- Server list
CREATE TABLE servers (
    id SERIAL PRIMARY KEY,
    server_name VARCHAR(50) NOT NULL UNIQUE,
    is_active BOOLEAN DEFAULT TRUE,
    region VARCHAR(20), -- "NA", "EU", "JP"
    added_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Insert known servers
INSERT INTO servers (server_name, region) VALUES
    ('Asura', 'NA'),
    ('Bahamut', 'NA'),
    ('Bismarck', 'NA'),
    ('Carbuncle', 'NA'),
    ('Cerberus', 'EU'),
    ('Fenrir', 'NA'),
    ('Lakshmi', 'NA'),
    ('Leviathan', 'NA'),
    ('Odin', 'EU'),
    ('Phoenix', 'EU'),
    ('Quetzalcoatl', 'NA'),
    ('Ragnarok', 'EU'),
    ('Shiva', 'EU'),
    ('Siren', 'NA'),
    ('Valefor', 'NA')
ON CONFLICT (server_name) DO NOTHING;

-- Grant permissions (adjust username as needed)
-- GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO ffxi_scraper;
-- GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO ffxi_scraper;

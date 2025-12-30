-- Trading Automation Schema Extensions
-- Add these tables to support automated trading workflows

-- Watch list for monitored items
CREATE TABLE IF NOT EXISTS watch_list_items (
    id SERIAL PRIMARY KEY,
    item_id INTEGER NOT NULL REFERENCES items(item_id),
    server_name VARCHAR(50) NOT NULL,

    -- Strategy configuration
    strategy_type VARCHAR(50) NOT NULL,  -- 'buy_below', 'sell_above', 'flip', 'craft'
    strategy_config JSONB NOT NULL,      -- Strategy-specific settings

    -- Constraints
    max_price INTEGER,                   -- Max buy price (for buy strategies)
    min_price INTEGER,                   -- Min sell price (for sell strategies)
    target_quantity INTEGER,             -- How many to acquire
    max_budget INTEGER,                  -- Max total spend

    -- Status
    is_active BOOLEAN DEFAULT TRUE,
    times_triggered INTEGER DEFAULT 0,
    last_triggered_at TIMESTAMP,

    -- Metadata
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    notes TEXT,

    UNIQUE(item_id, server_name, strategy_type)
);

-- Trading actions queue
CREATE TABLE IF NOT EXISTS trading_actions (
    id SERIAL PRIMARY KEY,
    watch_list_item_id INTEGER REFERENCES watch_list_items(id),

    -- Action details
    item_id INTEGER NOT NULL REFERENCES items(item_id),
    server_name VARCHAR(50) NOT NULL,
    action_type VARCHAR(20) NOT NULL,    -- 'buy', 'sell', 'relist', 'craft'

    -- Price/quantity
    target_price INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    total_cost INTEGER NOT NULL,

    -- Execution
    status VARCHAR(20) DEFAULT 'pending', -- 'pending', 'approved', 'executed', 'cancelled', 'expired'
    priority INTEGER DEFAULT 0,           -- Higher = more urgent

    -- Context
    trigger_reason TEXT,                  -- Why was this action created?
    market_snapshot JSONB,                -- Market conditions at time of creation

    -- Timestamps
    created_at TIMESTAMP DEFAULT NOW(),
    approved_at TIMESTAMP,
    executed_at TIMESTAMP,
    expires_at TIMESTAMP,                 -- Auto-cancel if not executed by this time

    -- Execution details
    actual_price INTEGER,                 -- Price actually paid/received
    actual_quantity INTEGER,              -- Quantity actually traded
    execution_notes TEXT
);

-- Trading strategies (templates)
CREATE TABLE IF NOT EXISTS trading_strategies (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT,

    -- Strategy configuration
    strategy_type VARCHAR(50) NOT NULL,   -- 'buy_below', 'flip', 'craft', etc.
    server_name VARCHAR(50),              -- NULL = apply to all servers
    config JSONB NOT NULL,

    -- Filters
    min_profit_margin DECIMAL(5,2),       -- Min profit %
    max_investment INTEGER,               -- Max spend per item
    min_velocity DECIMAL(8,2),            -- Min sales/day
    risk_tolerance VARCHAR(20),           -- 'low', 'medium', 'high'

    -- Status
    is_active BOOLEAN DEFAULT TRUE,
    times_applied INTEGER DEFAULT 0,

    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Portfolio positions (track owned items)
CREATE TABLE IF NOT EXISTS portfolio_positions (
    id SERIAL PRIMARY KEY,
    item_id INTEGER NOT NULL REFERENCES items(item_id),
    server_name VARCHAR(50) NOT NULL,

    -- Holdings
    quantity_owned INTEGER DEFAULT 0,
    average_buy_price INTEGER,
    total_invested INTEGER DEFAULT 0,

    -- Value tracking
    current_market_price INTEGER,
    current_value INTEGER,
    unrealized_profit INTEGER,
    unrealized_profit_pct DECIMAL(8,2),

    -- Transaction history
    total_bought INTEGER DEFAULT 0,
    total_sold INTEGER DEFAULT 0,
    realized_profit INTEGER DEFAULT 0,

    -- Timestamps
    first_acquired_at TIMESTAMP,
    last_updated TIMESTAMP DEFAULT NOW(),

    UNIQUE(item_id, server_name)
);

-- Trade execution log
CREATE TABLE IF NOT EXISTS trade_executions (
    id SERIAL PRIMARY KEY,
    trading_action_id INTEGER REFERENCES trading_actions(id),
    portfolio_position_id INTEGER REFERENCES portfolio_positions(id),

    -- Trade details
    item_id INTEGER NOT NULL REFERENCES items(item_id),
    server_name VARCHAR(50) NOT NULL,
    trade_type VARCHAR(20) NOT NULL,      -- 'buy', 'sell'

    price INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    total_amount INTEGER NOT NULL,

    -- Context
    execution_method VARCHAR(50),         -- 'manual', 'webhook', 'api'
    market_conditions JSONB,              -- Market state at execution

    executed_at TIMESTAMP DEFAULT NOW(),
    notes TEXT
);

-- Notification preferences
CREATE TABLE IF NOT EXISTS notification_settings (
    id SERIAL PRIMARY KEY,
    setting_name VARCHAR(100) UNIQUE NOT NULL,
    setting_value JSONB NOT NULL,
    is_enabled BOOLEAN DEFAULT TRUE,
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_watch_list_active ON watch_list_items(is_active) WHERE is_active = TRUE;
CREATE INDEX IF NOT EXISTS idx_watch_list_item_server ON watch_list_items(item_id, server_name);
CREATE INDEX IF NOT EXISTS idx_trading_actions_status ON trading_actions(status);
CREATE INDEX IF NOT EXISTS idx_trading_actions_pending ON trading_actions(status, priority DESC) WHERE status = 'pending';
CREATE INDEX IF NOT EXISTS idx_portfolio_positions_item ON portfolio_positions(item_id, server_name);
CREATE INDEX IF NOT EXISTS idx_trade_executions_item ON trade_executions(item_id, server_name, executed_at);

-- Views for common queries

-- Active watch list with current market data
CREATE OR REPLACE VIEW v_active_watch_list AS
SELECT
    w.id,
    w.item_id,
    i.name AS item_name,
    w.server_name,
    w.strategy_type,
    w.strategy_config,
    w.max_price,
    w.min_price,
    w.target_quantity,
    w.max_budget,
    w.times_triggered,
    w.last_triggered_at,
    m.median_price AS current_price,
    m.current_stock,
    m.sales_per_day,
    m.last_updated AS market_updated_at,
    CASE
        WHEN w.strategy_type = 'buy_below' AND m.median_price <= w.max_price THEN TRUE
        WHEN w.strategy_type = 'sell_above' AND m.median_price >= w.min_price THEN TRUE
        ELSE FALSE
    END AS conditions_met
FROM watch_list_items w
JOIN items i ON w.item_id = i.item_id
LEFT JOIN market_stats m ON w.item_id = m.item_id AND w.server_name = m.server_name
WHERE w.is_active = TRUE;

-- Pending actions with item details
CREATE OR REPLACE VIEW v_pending_actions AS
SELECT
    a.id,
    a.item_id,
    i.name AS item_name,
    a.server_name,
    a.action_type,
    a.target_price,
    a.quantity,
    a.total_cost,
    a.priority,
    a.trigger_reason,
    a.created_at,
    a.expires_at,
    m.median_price AS current_market_price,
    m.current_stock AS current_stock,
    CASE
        WHEN a.action_type = 'buy' AND m.median_price <= a.target_price THEN 'GOOD'
        WHEN a.action_type = 'sell' AND m.median_price >= a.target_price THEN 'GOOD'
        WHEN a.expires_at < NOW() THEN 'EXPIRED'
        ELSE 'STALE'
    END AS action_status
FROM trading_actions a
JOIN items i ON a.item_id = i.item_id
LEFT JOIN market_stats m ON a.item_id = m.item_id AND a.server_name = m.server_name
WHERE a.status = 'pending'
ORDER BY a.priority DESC, a.created_at ASC;

-- Portfolio summary
CREATE OR REPLACE VIEW v_portfolio_summary AS
SELECT
    p.id,
    p.item_id,
    i.name AS item_name,
    p.server_name,
    p.quantity_owned,
    p.average_buy_price,
    p.total_invested,
    m.median_price AS current_market_price,
    p.quantity_owned * m.median_price AS current_value,
    (p.quantity_owned * m.median_price) - p.total_invested AS unrealized_profit,
    CASE
        WHEN p.total_invested > 0
        THEN (((p.quantity_owned * m.median_price) - p.total_invested) / p.total_invested::DECIMAL * 100)
        ELSE 0
    END AS unrealized_profit_pct,
    p.realized_profit,
    p.total_bought,
    p.total_sold,
    m.sales_per_day,
    CASE
        WHEN m.sales_per_day > 0
        THEN p.quantity_owned / m.sales_per_day
        ELSE 999
    END AS days_to_liquidate
FROM portfolio_positions p
JOIN items i ON p.item_id = i.item_id
LEFT JOIN market_stats m ON p.item_id = m.item_id AND p.server_name = m.server_name
WHERE p.quantity_owned > 0;

-- Trading performance metrics
CREATE OR REPLACE VIEW v_trading_metrics AS
SELECT
    server_name,
    COUNT(DISTINCT item_id) AS items_traded,
    COUNT(*) AS total_trades,
    SUM(CASE WHEN trade_type = 'buy' THEN quantity ELSE 0 END) AS total_bought,
    SUM(CASE WHEN trade_type = 'sell' THEN quantity ELSE 0 END) AS total_sold,
    SUM(CASE WHEN trade_type = 'buy' THEN total_amount ELSE 0 END) AS total_spent,
    SUM(CASE WHEN trade_type = 'sell' THEN total_amount ELSE 0 END) AS total_revenue,
    SUM(CASE WHEN trade_type = 'sell' THEN total_amount ELSE 0 END) -
    SUM(CASE WHEN trade_type = 'buy' THEN total_amount ELSE 0 END) AS net_profit,
    AVG(CASE WHEN trade_type = 'buy' THEN price ELSE NULL END) AS avg_buy_price,
    AVG(CASE WHEN trade_type = 'sell' THEN price ELSE NULL END) AS avg_sell_price
FROM trade_executions
GROUP BY server_name;

-- Stored functions

-- Function to evaluate watch list and create actions
CREATE OR REPLACE FUNCTION evaluate_watch_list()
RETURNS TABLE(
    watch_item_id INTEGER,
    item_name VARCHAR,
    action_created BOOLEAN,
    reason TEXT
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        w.id,
        i.name,
        FALSE,
        'Not implemented - use Python WatchList class'::TEXT
    FROM watch_list_items w
    JOIN items i ON w.item_id = i.item_id
    WHERE w.is_active = TRUE
    LIMIT 0;
END;
$$ LANGUAGE plpgsql;

-- Function to update portfolio after trade execution
CREATE OR REPLACE FUNCTION update_portfolio_position(
    p_item_id INTEGER,
    p_server_name VARCHAR,
    p_trade_type VARCHAR,
    p_quantity INTEGER,
    p_price INTEGER
) RETURNS VOID AS $$
DECLARE
    v_position_id INTEGER;
    v_current_qty INTEGER;
    v_current_invested INTEGER;
    v_new_avg_price INTEGER;
BEGIN
    -- Get or create position
    SELECT id, quantity_owned, total_invested
    INTO v_position_id, v_current_qty, v_current_invested
    FROM portfolio_positions
    WHERE item_id = p_item_id AND server_name = p_server_name;

    IF NOT FOUND THEN
        INSERT INTO portfolio_positions (item_id, server_name, quantity_owned, total_invested, first_acquired_at)
        VALUES (p_item_id, p_server_name, 0, 0, NOW())
        RETURNING id INTO v_position_id;
        v_current_qty := 0;
        v_current_invested := 0;
    END IF;

    -- Update based on trade type
    IF p_trade_type = 'buy' THEN
        UPDATE portfolio_positions SET
            quantity_owned = quantity_owned + p_quantity,
            total_invested = total_invested + (p_price * p_quantity),
            total_bought = total_bought + p_quantity,
            average_buy_price = (total_invested + (p_price * p_quantity)) / (quantity_owned + p_quantity),
            last_updated = NOW()
        WHERE id = v_position_id;
    ELSIF p_trade_type = 'sell' THEN
        UPDATE portfolio_positions SET
            quantity_owned = quantity_owned - p_quantity,
            total_sold = total_sold + p_quantity,
            realized_profit = realized_profit + ((p_price - average_buy_price) * p_quantity),
            last_updated = NOW()
        WHERE id = v_position_id;
    END IF;
END;
$$ LANGUAGE plpgsql;

-- Comments
COMMENT ON TABLE watch_list_items IS 'Items being monitored for trading opportunities';
COMMENT ON TABLE trading_actions IS 'Queue of buy/sell actions waiting for execution';
COMMENT ON TABLE trading_strategies IS 'Reusable trading strategy templates';
COMMENT ON TABLE portfolio_positions IS 'Current holdings and P/L tracking';
COMMENT ON TABLE trade_executions IS 'Historical record of all trades executed';

# Market Automation & Trading Bot Features

## Overview

This document outlines the design for automated market trading features that work with the FFXI AH scraper. These features help automate buy/sell decisions based on real-time price data and user-defined strategies.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Market Automation System                  │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌──────────────┐      ┌──────────────┐      ┌───────────┐ │
│  │   Price      │      │   Trading    │      │  Action   │ │
│  │   Monitor    │─────▶│   Strategy   │─────▶│  Queue    │ │
│  │   (Scraper)  │      │   Engine     │      │           │ │
│  └──────────────┘      └──────────────┘      └───────────┘ │
│         │                      │                     │      │
│         │                      │                     │      │
│         ▼                      ▼                     ▼      │
│  ┌──────────────┐      ┌──────────────┐      ┌───────────┐ │
│  │  PostgreSQL  │      │   Rules      │      │   Alert   │ │
│  │   Database   │      │   Config     │      │   System  │ │
│  └──────────────┘      └──────────────┘      └───────────┘ │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

## Key Components

### 1. Trading Strategy Engine

Define rules for when to buy/sell items based on market conditions.

**Features:**
- Price threshold monitoring (buy below X, sell above Y)
- Volume-based triggers (only trade if velocity > N)
- Profit margin calculations (don't buy unless margin > X%)
- Portfolio management (max investment limits per item)
- Time-based rules (only trade during certain hours)
- Volatility filters (avoid high-volatility items)

### 2. Watch List Manager

Track specific items with custom triggers.

**Features:**
- Multi-item monitoring
- Per-item price targets (buy/sell thresholds)
- Stock alerts (notify when stock < N)
- Price spike detection
- Competition monitoring

### 3. Action Queue

Queue of buy/sell actions waiting for execution.

**Features:**
- Priority-based queue
- Action validation (ensure price still valid)
- Dry-run mode (log actions without executing)
- Manual approval workflow
- Batch processing

### 4. Trade Execution Layer

**IMPORTANT: This is where user integration happens**

The scraper provides the **data and decision-making** but does NOT automate actual in-game actions. Users must:

- Manually execute trades in-game, OR
- Integrate with their own automation tools (if permitted by SE)
- Use the action queue as a "shopping list"

## Use Cases

### Use Case 1: REMA Material Collector

**Goal:** Auto-buy Alex/Beit/Heavy Metal Plates at target prices

```python
from ffxi_ah_scraper.automation.watch_list import WatchList
from ffxi_ah_scraper.automation.strategies import BuyBelowStrategy

# Create watch list for REMA materials
watch_list = WatchList(session)

# Add items with buy triggers
watch_list.add_item(
    item_id=8711,  # Alexandrite
    strategy=BuyBelowStrategy(
        max_price=15000,        # Buy only if <= 15k
        min_stock=10,           # Only if at least 10 available
        max_quantity=99,        # Buy up to 99
        budget=1485000          # Max total spend: 1.485M
    )
)

watch_list.add_item(
    item_id=8712,  # Beitetsu
    strategy=BuyBelowStrategy(
        max_price=25000,
        min_stock=5,
        max_quantity=50,
        budget=1250000
    )
)

# Start monitoring (checks every N minutes)
watch_list.start_monitoring(interval_minutes=15)

# When conditions met, actions are queued
actions = watch_list.get_pending_actions()
# [{"action": "buy", "item": "Alexandrite", "price": 14500, "qty": 10}]
```

### Use Case 2: Profit-Driven Trader

**Goal:** Auto-identify and trade items with good flip potential

```python
from ffxi_ah_scraper.automation.strategies import FlipStrategy

flip = FlipStrategy(
    min_profit_margin=30.0,      # 30%+ margin
    min_velocity=1.0,            # 1+ sales/day
    max_investment=500000,       # 500k max per item
    risk_tolerance="low",        # Low risk only
    portfolio_max=5              # Max 5 items at once
)

# Scan market for opportunities
opportunities = flip.find_opportunities(server_name="Asura")

# Auto-queue buy actions for best opportunities
for opp in opportunities[:5]:
    flip.queue_action(opp)

# Review and approve
pending = flip.get_pending_actions()
flip.approve_action(pending[0])  # Manual approval
```

### Use Case 3: Undercut Bot

**Goal:** Monitor your listings and auto-adjust prices to stay competitive

```python
from ffxi_ah_scraper.automation.strategies import UndercutStrategy

undercut = UndercutStrategy(
    min_price=10000,          # Never go below 10k
    undercut_amount=100,      # Undercut by 100 gil
    max_undercuts=3,          # Max 3 price drops
    check_interval=30         # Check every 30 min
)

# Track your active listings
undercut.add_listing(
    item_id=4096,
    your_price=15000,
    quantity=12
)

# Monitor and suggest repricing
suggestions = undercut.check_competition(server_name="Asura")
# [{"item": "Fire Crystal", "current": 15000, "suggested": 14900}]
```

### Use Case 4: Crafting Automation

**Goal:** Auto-buy materials when profitable, track craft queue

```python
from ffxi_ah_scraper.automation.strategies import CraftingStrategy

crafting = CraftingStrategy(
    min_profit_margin=20.0,      # 20%+ margin required
    success_rate=0.85,           # Assume 85% success
    include_hq_value=True        # Factor in HQ prices
)

# Monitor craftable items
crafting.monitor_recipe(
    recipe_id=123,
    max_material_cost=50000,     # Buy materials if < 50k total
    auto_buy_materials=True      # Queue material purchases
)

# Get craft queue
queue = crafting.get_craft_queue()
# [{"item": "Shihei", "profit": 5000, "materials_ready": True}]
```

## Implementation Plan

### Phase 1: Watch List & Monitoring (Data-Only)
- ✅ Already have: Price tracking, profit analyzer
- ⚠️ Need: Watch list database table
- ⚠️ Need: Continuous monitoring service
- ⚠️ Need: Action queue table

### Phase 2: Strategy Engine
- ⚠️ Need: Strategy base class and implementations
- ⚠️ Need: Rule evaluation engine
- ⚠️ Need: Trigger detection logic

### Phase 3: Action Queue & Notifications
- ⚠️ Need: Action queue management
- ⚠️ Need: Notification system (email, Discord, Slack)
- ⚠️ Need: Manual approval workflow

### Phase 4: External Integration Hooks
- ⚠️ Need: REST API for action queue
- ⚠️ Need: Webhook support for triggers
- ⚠️ Need: Export formats for third-party tools

## Data Schema Extensions

### New Tables

```sql
-- Watch list items
CREATE TABLE watch_list_items (
    id SERIAL PRIMARY KEY,
    item_id INTEGER NOT NULL REFERENCES items(item_id),
    server_name VARCHAR(50) NOT NULL,
    strategy_type VARCHAR(50) NOT NULL,
    strategy_config JSONB NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Trading actions queue
CREATE TABLE trading_actions (
    id SERIAL PRIMARY KEY,
    item_id INTEGER NOT NULL REFERENCES items(item_id),
    server_name VARCHAR(50) NOT NULL,
    action_type VARCHAR(20) NOT NULL,  -- 'buy', 'sell', 'relist'
    target_price INTEGER,
    quantity INTEGER,
    total_cost INTEGER,
    status VARCHAR(20) DEFAULT 'pending',  -- 'pending', 'approved', 'executed', 'cancelled'
    trigger_reason TEXT,
    priority INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT NOW(),
    executed_at TIMESTAMP,
    metadata JSONB
);

-- Trading strategies
CREATE TABLE trading_strategies (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    strategy_type VARCHAR(50) NOT NULL,
    server_name VARCHAR(50),
    config JSONB NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Portfolio tracking
CREATE TABLE portfolio_positions (
    id SERIAL PRIMARY KEY,
    item_id INTEGER NOT NULL REFERENCES items(item_id),
    server_name VARCHAR(50) NOT NULL,
    quantity_owned INTEGER DEFAULT 0,
    average_buy_price INTEGER,
    total_invested INTEGER,
    current_value INTEGER,
    unrealized_profit INTEGER,
    last_updated TIMESTAMP DEFAULT NOW()
);
```

## Configuration Example

```yaml
# trading_config.yaml

watch_lists:
  rema_materials:
    server: "Asura"
    check_interval: 15  # minutes
    items:
      - item_id: 8711  # Alexandrite
        max_price: 15000
        min_stock: 10
        max_quantity: 99

      - item_id: 8712  # Beitetsu
        max_price: 25000
        min_stock: 5
        max_quantity: 50

strategies:
  auto_flip:
    type: "profit_driven"
    min_profit_margin: 30.0
    min_velocity: 1.0
    max_investment: 500000
    risk_tolerance: "low"
    auto_execute: false  # Require manual approval

  craft_automation:
    type: "crafting"
    min_profit_margin: 20.0
    auto_buy_materials: true
    max_material_cost: 100000

notifications:
  discord:
    webhook_url: "https://discord.com/api/webhooks/..."
    notify_on:
      - "action_queued"
      - "price_threshold_met"
      - "profit_opportunity"

  email:
    smtp_server: "smtp.gmail.com"
    from_address: "alerts@example.com"
    to_addresses: ["you@example.com"]

execution:
  mode: "manual"  # "manual", "semi-auto", "webhook"
  dry_run: true   # Log actions without queuing
  require_approval: true
```

## Safety Features

### 1. Budget Limits
- Global budget cap (max total invested)
- Per-item budget limits
- Daily spending limits

### 2. Risk Management
- Volatility filters (avoid unstable items)
- Stock availability checks (don't buy illiquid items)
- Competition analysis (avoid oversaturated markets)
- Stop-loss rules (sell if price drops > X%)

### 3. Sanity Checks
- Price validation (reject if price > historical max * 1.5)
- Quantity validation (don't buy more than N-day supply)
- Duplicate detection (avoid double-buying)
- Cooldown periods (don't trade same item too frequently)

### 4. Manual Controls
- Dry-run mode (test without real actions)
- Manual approval required for high-value trades
- Emergency stop button
- Action queue review/edit

## Ethical Considerations

**IMPORTANT:**

1. **This system provides DATA and RECOMMENDATIONS only**
   - It does NOT interact with the game client
   - It does NOT perform automated in-game actions
   - Users must manually execute trades

2. **Respect Square Enix Terms of Service**
   - Do not use third-party tools to automate gameplay
   - Do not use this to gain unfair advantages
   - Use responsibly and ethically

3. **Intended Use Cases:**
   - ✅ Market research and analysis
   - ✅ Price monitoring and alerts
   - ✅ Shopping list generation
   - ✅ Opportunity identification
   - ❌ Automated bot trading (ToS violation)
   - ❌ Market manipulation
   - ❌ Unfair competitive advantage

## Next Steps

Would you like me to:

1. **Implement watch list system** - Database tables + monitoring service
2. **Build strategy engine** - Rule evaluation and trigger detection
3. **Create action queue** - Queue management + approval workflow
4. **Add notification system** - Discord/email/Slack alerts
5. **Build REST API** - External integration for user tools

Let me know which features you'd like to prioritize!

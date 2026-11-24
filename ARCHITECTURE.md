# FFXI AH Data Aggregation Platform - Architecture

## Vision

A **comprehensive FFXI economy data platform** that:
1. Continuously scrapes ALL items from ALL servers
2. Provides instant price checks via mobile API
3. Identifies money-saving opportunities for players
4. Tracks market trends and price history
5. Powers analysis tools and third-party apps

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    FFXI AH Data Platform                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────┐      ┌──────────────┐      ┌──────────────┐  │
│  │   Scrapers   │─────▶│  PostgreSQL  │◀─────│    Cache     │  │
│  │  (Cron Jobs) │      │   Database   │      │    (Redis)   │  │
│  └──────────────┘      └──────────────┘      └──────────────┘  │
│         │                       │                     │         │
│         │                       │                     │         │
│         ▼                       ▼                     ▼         │
│  ┌──────────────┐      ┌──────────────┐      ┌──────────────┐  │
│  │   Analysis   │      │  REST API    │      │   Mobile     │  │
│  │   Engine     │      │  (FastAPI)   │      │     App      │  │
│  └──────────────┘      └──────────────┘      └──────────────┘  │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Component Design

### 1. Data Collection Layer

**Cron Jobs (24/7 scraping):**

```python
# Scrape schedule
00:00 - Full item catalog update (all categories)
*/15 * * * * - Popular items (high-velocity)
*/60 * * * * - Standard items (medium-velocity)
*/360 * * * * - Rare items (low-velocity)
```

**Multi-Server Strategy:**
- Scrape all 16+ servers in parallel
- Stagger requests (rate limiting per server)
- Store server-specific pricing
- Enable cross-server comparison

**Item Set Coverage:**
```
Total items to track: ~10,000+
├─ Magic Spells: ~500 items
├─ Equipment: ~5,000 items
├─ Consumables: ~1,000 items
├─ Materials: ~2,500 items
└─ Currency/Special: ~1,000 items
```

---

### 2. Database Schema (Enhanced)

**New Tables for Platform:**

```sql
-- Server metadata
CREATE TABLE servers (
    server_id SERIAL PRIMARY KEY,
    server_name VARCHAR(50) UNIQUE,
    region VARCHAR(20),
    is_active BOOLEAN DEFAULT TRUE,
    last_scraped TIMESTAMP
);

-- Comprehensive item catalog
CREATE TABLE item_catalog (
    item_id INTEGER PRIMARY KEY,
    item_name VARCHAR(200),
    category_id INTEGER,
    subcategory VARCHAR(100),
    level_req INTEGER,
    jobs TEXT,
    is_rare BOOLEAN,
    is_ex BOOLEAN,
    stack_size INTEGER,
    icon_url VARCHAR(500),
    last_updated TIMESTAMP
);

-- Price snapshots (time-series data)
CREATE TABLE price_snapshots (
    id BIGSERIAL PRIMARY KEY,
    item_id INTEGER REFERENCES item_catalog(item_id),
    server_id INTEGER REFERENCES servers(server_id),
    median_price INTEGER,
    stock INTEGER,
    sales_per_day DECIMAL(8,2),
    snapshot_time TIMESTAMP DEFAULT NOW(),
    INDEX idx_snapshots_lookup (item_id, server_id, snapshot_time DESC)
);

-- Scrape metadata (track coverage)
CREATE TABLE scrape_coverage (
    id SERIAL PRIMARY KEY,
    server_id INTEGER,
    category VARCHAR(100),
    items_scraped INTEGER,
    items_failed INTEGER,
    duration_seconds INTEGER,
    completed_at TIMESTAMP,
    status VARCHAR(20)
);
```

---

### 3. Cron Job System

**File:** `cron/master_scraper.py`

```python
#!/usr/bin/env python3
"""
Master scraper - runs continuously via cron
Orchestrates all scraping jobs across servers and categories
"""

import schedule
import time
from concurrent.futures import ThreadPoolExecutor

SERVERS = [
    "Asura", "Bahamut", "Carbuncle", "Cerberus", "Fenrir",
    "Lakshmi", "Leviathan", "Odin", "Phoenix", "Quetzalcoatl",
    "Ragnarok", "Shiva", "Siren", "Valefor", "Bismarck", "Ramuh"
]

CATEGORIES = {
    "high_priority": [  # Every 15 min
        "white_magic", "black_magic", "medicines",
        "food_meals", "crystals"
    ],
    "medium_priority": [  # Every hour
        "red_magic", "ninja_tools", "ingredients"
    ],
    "low_priority": [  # Every 6 hours
        "equipment", "currency", "furnishings"
    ]
}

def scrape_category(server, category):
    """Scrape a single category on one server"""
    scraper = ItemSetScraper(server, category)
    results = scraper.run()
    db.store_results(results)

def scrape_high_priority():
    """Scrape high-velocity items (every 15 min)"""
    with ThreadPoolExecutor(max_workers=8) as executor:
        for server in SERVERS:
            for category in CATEGORIES["high_priority"]:
                executor.submit(scrape_category, server, category)

def scrape_medium_priority():
    """Scrape medium-velocity items (hourly)"""
    # Similar pattern...

def scrape_low_priority():
    """Scrape low-velocity items (every 6h)"""
    # Similar pattern...

# Schedule jobs
schedule.every(15).minutes.do(scrape_high_priority)
schedule.every(1).hour.do(scrape_medium_priority)
schedule.every(6).hours.do(scrape_low_priority)

# Run forever
while True:
    schedule.run_pending()
    time.sleep(60)
```

---

### 4. Mobile API (FastAPI)

**File:** `api/main.py`

```python
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import redis

app = FastAPI(title="FFXI AH API")
cache = redis.Redis(host='localhost', port=6379, db=0)

@app.get("/api/v1/price/{item_id}")
async def get_price(item_id: int, server: str = "Asura"):
    """Get current price for an item"""
    # Check cache first (5-minute TTL)
    cache_key = f"price:{server}:{item_id}"
    cached = cache.get(cache_key)

    if cached:
        return json.loads(cached)

    # Query database
    price_data = db.get_latest_price(item_id, server)

    # Cache for 5 minutes
    cache.setex(cache_key, 300, json.dumps(price_data))

    return price_data

@app.get("/api/v1/item/{item_id}/best-source")
async def best_source(item_id: int, server: str = "Asura"):
    """Get cheapest acquisition method"""
    analyzer = CostAnalyzer(db)
    result = analyzer.analyze_all_costs(item_id, server)
    return result

@app.get("/api/v1/savings/category/{category}")
async def category_savings(category: str, server: str = "Asura"):
    """Show savings for an entire category (e.g., WHM spells)"""
    items = db.get_category_items(category)

    savings_report = []
    for item in items:
        analysis = analyzer.analyze_all_costs(item.id, server)
        if analysis['best_method'] == 'vendor':
            ah_price = analysis['auction_house']['price']
            vendor_price = analysis['vendor']['price']
            savings = ah_price - vendor_price

            savings_report.append({
                "item_name": item.name,
                "vendor_price": vendor_price,
                "ah_price": ah_price,
                "savings": savings
            })

    return {
        "category": category,
        "total_savings": sum(s['savings'] for s in savings_report),
        "items": savings_report
    }

@app.get("/api/v1/trending/{server}")
async def trending_items(server: str, change_type: str = "spike"):
    """Get trending items (price spikes/drops)"""
    tracker = PriceTracker(db)
    trending = tracker.get_trending_items(server, change_type, limit=20)
    return trending

@app.get("/api/v1/compare-servers/{item_id}")
async def compare_servers(item_id: int):
    """Compare price across all servers"""
    prices = {}
    for server in SERVERS:
        price = db.get_latest_price(item_id, server)
        prices[server] = price

    # Find cheapest/most expensive
    sorted_prices = sorted(prices.items(), key=lambda x: x[1]['median_price'])

    return {
        "item_id": item_id,
        "cheapest_server": sorted_prices[0],
        "most_expensive_server": sorted_prices[-1],
        "all_servers": prices
    }
```

---

### 5. Data Coverage Plan

**Phase 1: Core Items (Week 1)**
- All magic spells (WHM, BLM, RDM, etc.)
- Medicines and consumables
- Crystals
- Common food items
- **~1,500 items across all servers**

**Phase 2: Popular Items (Week 2-3)**
- Ninja tools, Bard instruments
- Popular equipment (AF, REMA materials)
- Crafting ingredients
- **~5,000 items total**

**Phase 3: Complete Catalog (Month 1)**
- All categories
- Full equipment database
- Rare/EX items
- **~10,000+ items total**

---

### 6. Mobile App Features

**Quick Price Check:**
```
User: "Cure II"
App:
  Bahamut: 18,000 gil (AH) | 1,440 gil (Vendor - 92% cheaper!)
  Vendor: Regine in Northern San d'Oria
```

**Smart Shopping List:**
```
User adds: [Cure, Cure II, Protect, Shell, Raise]
App calculates:
  Total AH cost: 196,500 gil
  Total smart cost: 46,740 gil
  YOU SAVE: 149,760 gil (76%)

  Shopping plan:
  1. Visit Regine in N. San d'Oria (1,740 gil)
  2. Complete "The Fanged One" quest (FREE Raise)
  3. Buy Teleport-Holla from AH (45,000 gil)
```

**Price Alerts:**
```
User: "Alert me if Alexandrite drops below 15k on Asura"
App: ✅ Alert created
[Later] 🔔 Alexandrite is now 14,500 gil! (-3.3%)
```

---

### 7. Deployment

**Server Requirements:**
- **Web Server**: DigitalOcean droplet ($12/mo) or AWS EC2
- **Database**: PostgreSQL (managed service recommended)
- **Cache**: Redis (for API performance)
- **Cron**: systemd timers or AWS EventBridge

**Docker Compose Setup:**
```yaml
version: '3.8'
services:
  postgres:
    image: postgres:15
    volumes:
      - pgdata:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine

  scraper:
    build: .
    command: python cron/master_scraper.py
    depends_on:
      - postgres
      - redis

  api:
    build: .
    command: uvicorn api.main:app --host 0.0.0.0
    ports:
      - "8000:8000"
    depends_on:
      - postgres
      - redis
```

---

## Implementation Priority

1. **✅ Complete** - Base scraper, analyzers, database
2. **🔄 In Progress** - Item set catalog
3. **📋 Next Steps:**
   - [ ] Build comprehensive item sets (all categories)
   - [ ] Multi-server scraper
   - [ ] Cron job orchestration
   - [ ] REST API endpoints
   - [ ] Redis caching layer
   - [ ] Mobile app (React Native or Flutter)

---

## Cost Estimates

**Monthly Operating Costs:**
- Server (DigitalOcean): $12/mo
- PostgreSQL (managed): $15/mo
- Redis (managed): $10/mo
- Domain + SSL: $2/mo
- **Total: ~$40/month**

**Development Time:**
- Multi-server scraper: 1 week
- API development: 1 week
- Mobile app: 2-4 weeks
- **Total: 4-6 weeks for MVP**

---

## Next Immediate Steps

1. Build complete item set catalog
2. Test multi-server scraping
3. Set up PostgreSQL database
4. Create API skeleton
5. Deploy to server with cron jobs

This becomes a **valuable community tool** for FFXI players!

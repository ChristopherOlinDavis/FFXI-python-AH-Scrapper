# Future Enhancements

This document outlines potential improvements and new features for the FFXI AH Scraper.

## High Priority

### 1. Real-Time Notifications
**Status:** Planned
**Effort:** Medium
**Value:** High

Add Discord/Slack/Email notifications when:
- Watch list triggers (price hits target)
- Price alerts fire (spike/drop detected)
- Profitable opportunities found

```python
# Discord webhook example
def send_discord_alert(item_name, trigger_reason, price):
    webhook_url = os.getenv("DISCORD_WEBHOOK")
    payload = {
        "content": f"🔔 **{item_name}** - {trigger_reason}\nPrice: {price:,} gil"
    }
    requests.post(webhook_url, json=payload)
```

**Files to create:**
- `src/ffxi_ah_scraper/notifications/discord.py`
- `src/ffxi_ah_scraper/notifications/slack.py`
- `src/ffxi_ah_scraper/notifications/email.py`

---

### 2. Historical Price Charts
**Status:** Planned
**Effort:** Medium
**Value:** High

Visualize price trends over time:
- Line charts showing price history
- Identify patterns (weekly, monthly cycles)
- "Best time to buy" recommendations

```python
import matplotlib.pyplot as plt

def plot_price_history(item_id, server, days=30):
    prices = get_price_history(item_id, server, days)
    plt.plot(prices['date'], prices['median_price'])
    plt.title(f"Price History: {item_name}")
    plt.show()
```

**Dependencies:** `matplotlib` or `plotly`
**Files to create:** `src/ffxi_ah_scraper/visualizations/charts.py`

---

### 3. Category Scraper Completion
**Status:** In Progress
**Effort:** Medium
**Value:** High

Complete the category browse scraper:
- Parse ffxiah.com/browse pages
- Handle pagination (100+ items)
- Extract all item metadata
- Auto-update item sets

**Files to update:** `examples/build_item_sets.py`

---

## Medium Priority

### 4. Multi-Server Arbitrage
**Status:** Planned
**Effort:** High
**Value:** Medium

Compare prices across servers for arbitrage opportunities:
```
Fire Crystal:
  Bahamut: 1,200 gil
  Asura: 1,800 gil (+50%)
  Opportunity: Buy on Bahamut, transfer, sell on Asura
```

**Requires:** Character on multiple servers
**Files to create:** `src/ffxi_ah_scraper/analyzers/arbitrage_analyzer.py`

---

### 5. HQ (High Quality) Item Support
**Status:** Planned
**Effort:** Medium
**Value:** Medium

Separate analysis for NQ vs HQ items:
- HQ price premium calculation
- HQ crafting profit analysis
- Success rate vs HQ rate modeling

**Database changes:**
- Add `quality` field to `items` table
- Separate `market_stats` for NQ/HQ

---

### 6. Craft Chain Analysis
**Status:** Planned
**Effort:** High
**Value:** Medium

Recursive material tree calculation:
```
Shihei (cost: 5,000 gil)
├─ Washi (2,000 gil)
│  ├─ Dandelion (500 gil)
│  └─ Rock Salt (200 gil)
├─ Kawa (1,500 gil)
└─ Earth Crystal (800 gil)
```

**Files to create:** `src/ffxi_ah_scraper/analyzers/craft_chain_analyzer.py`

---

### 7. Web Dashboard
**Status:** Planned
**Effort:** High
**Value:** High

Flask/FastAPI web interface:
- Browse watch lists
- View pending actions
- Price charts
- Mobile-friendly

**Tech stack:** Flask + Bootstrap or React
**Files to create:** `web/` directory

---

## Low Priority

### 8. Machine Learning Price Prediction
**Status:** Research
**Effort:** Very High
**Value:** Medium

Predict future prices based on:
- Historical trends
- Seasonal patterns (events, updates)
- Market velocity changes

**Dependencies:** `scikit-learn`, `tensorflow`
**Files to create:** `src/ffxi_ah_scraper/ml/price_predictor.py`

---

### 9. Excel/Google Sheets Export
**Status:** Planned
**Effort:** Low
**Value:** Low

Export data to spreadsheets:
- Auto-generate Excel files
- Google Sheets API integration
- Pre-formatted pivot tables

**Dependencies:** `openpyxl`, `gspread`

---

### 10. Shopping Cart Optimizer
**Status:** Planned
**Effort:** High
**Value:** Medium

Optimize bulk purchases:
```python
# Input: 20 items needed
# Output: Optimal acquisition plan
# - 10 from vendors (travel route)
# - 5 from AH
# - 5 from crafting
```

**Algorithm:** Traveling salesman + cost optimization

---

### 11. Server Transfer Advisor
**Status:** Planned
**Effort:** Medium
**Value:** Low

Compare server economies:
```
Your 10M gil on Bahamut =
  15M buying power on Asura (50% more expensive)
  12M buying power on Carbuncle (20% more expensive)
```

---

### 12. REST API
**Status:** Planned
**Effort:** Medium
**Value:** Medium

Expose data via API:
```
GET /api/items/{item_id}/price?server=Asura
GET /api/opportunities?min_profit=10000
POST /api/watchlist/add
```

**Tech:** FastAPI
**Files to create:** `api/` directory

---

### 13. Batch Import from CSV
**Status:** Planned
**Effort:** Low
**Value:** Medium

Import large datasets:
- Vendor lists from wikis
- Recipe databases
- Drop rate tables

**Files to create:** `examples/import_csv_data.py`

---

### 14. Crafting Calculator UI
**Status:** Planned
**Effort:** Medium
**Value:** Medium

Interactive craft planner:
- Select recipe
- Shows material costs
- Calculates profit margin
- Suggests alternatives

---

### 15. Price Alert Backtesting
**Status:** Planned
**Effort:** Medium
**Value:** Low

Test alert strategies on historical data:
```python
# "If I bought when price dropped 20%, how much profit?"
backtest_strategy(
    strategy="buy_on_drop",
    threshold=20,
    historical_days=90
)
```

---

## Implementation Priority Matrix

| Feature | Value | Effort | Priority |
|---------|-------|--------|----------|
| Notifications | High | Medium | **1** |
| Price Charts | High | Medium | **2** |
| Category Scraper | High | Medium | **3** |
| Web Dashboard | High | High | **4** |
| HQ Support | Medium | Medium | 5 |
| Craft Chains | Medium | High | 6 |
| Multi-Server | Medium | High | 7 |
| REST API | Medium | Medium | 8 |
| Shopping Cart | Medium | High | 9 |
| ML Prediction | Medium | Very High | 10 |

---

## Quick Wins (1-2 hours)

1. **Discord notifications** - Just webhook POST
2. **Excel export** - Use openpyxl
3. **CSV import** - Simple pandas read
4. **Basic charts** - matplotlib line plots
5. **API endpoints** - FastAPI minimal setup

---

## Contributing

Want to implement any of these? See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

Each enhancement should:
1. Have tests
2. Update documentation
3. Follow existing code style
4. Include example usage

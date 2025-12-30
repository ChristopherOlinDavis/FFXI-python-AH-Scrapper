# FFXI Auction House Scraper

A comprehensive Python scraper and analyzer for Final Fantasy XI (FFXI) auction house data. Scrape prices from multiple sources, store in PostgreSQL, and identify profitable gil-making opportunities through cost analysis, price tracking, and market intelligence.

## Features

### Core Scraping
- **Multi-source scraping**: ffxiah.com + BG Wiki vendor data
- **Flexible Browser Support**: Playwright or Selenium with headless mode
- **Bot Evasion**: User agent rotation, automation detection hiding
- **Batch Processing**: Scrape multiple items efficiently with rate limiting
- **Retry Logic**: Automatic retry with exponential backoff

### Database & Analytics
- **PostgreSQL Storage**: 12-table schema with relationships and indexes
- **SQLAlchemy ORM**: Type-safe models with full relationship mapping
- **Pre-built Views**: Common queries optimized (market summary, best prices)
- **Stored Functions**: Profit margin calculation, price trend analysis

### Intelligence & Analysis
- **Profit Analyzer**: Find gil-making opportunities (crafting, vendor flips, arbitrage)
- **Cost Comparison**: Compare AH, vendor, crafting, and farming costs
- **Price Tracking**: Auto-detect spikes/drops, volatility analysis
- **Market Intelligence**: Competition levels, risk assessment, velocity scoring

### Market Automation (NEW!)
- **Watch List**: Monitor specific items with custom price triggers
- **Action Queue**: Auto-generate buy/sell recommendations when conditions met
- **REMA Helper**: Auto-track Alexandrite, Beitetsu, Heavy Metal at target prices
- **Trading Strategies**: Reusable strategies for flipping, crafting, arbitrage
- **Portfolio Tracking**: Track holdings, P/L, and liquidation time
- **Notifications**: Discord/Email/Slack alerts (coming soon)

**⚠️ IMPORTANT**: Automation features provide data and recommendations only. Does NOT execute in-game actions. Manual trading required.

## Quick Navigation

- [Installation](#installation) - Get started in 5 minutes
- [Quick Start](#quick-start) - Run your first scrape
- [Profit Analysis](#profit-analysis-system) - Find gil-making opportunities
- [Price Tracking](#price-tracking--alerts) - Monitor price changes
- [Cost Comparison](#cost-analysis) - Compare acquisition methods
- [Database Schema](#database-schema) - Understand the data model
- [Example Workflows](#complete-example-workflows) - Common use cases
- [Troubleshooting](#troubleshooting) - Common issues & fixes

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt
python -m playwright install chromium

# 2. Setup database
createdb ffxi_scraper
python database/setup_database.py --create

# 3. Run your first scrape
python test_live_scrape.py

# 4. Import to database
python examples/import_data_to_db.py

# 5. Find profit opportunities!
python examples/find_profit_opportunities.py
```

## Project Structure

```
FFXI-python-AH-Scrapper/
├── src/ffxi_ah_scraper/
│   ├── scrapers/              # Web scraping modules
│   │   ├── ffxiah_scraper.py     # Primary scraper (ffxiah.com)
│   │   ├── bgwiki_scraper.py     # BG Wiki vendor data
│   │   ├── playwright_scraper.py # Playwright implementation
│   │   └── selenium_scraper.py   # Selenium implementation
│   ├── parsers/               # HTML parsing
│   │   ├── ffxiah_parser.py      # Parse auction house pages
│   │   └── bgwiki_parser.py      # Parse wiki vendor data
│   ├── database/              # PostgreSQL integration
│   │   ├── models.py             # SQLAlchemy models (12 tables)
│   │   ├── connection.py         # DB connection & session
│   │   ├── importers.py          # Data import utilities
│   │   └── schema.sql            # Views & stored functions
│   ├── analyzers/             # Intelligence & analysis
│   │   ├── profit_analyzer.py    # Find profit opportunities
│   │   ├── cost_analyzer.py      # Compare acquisition costs
│   │   └── price_tracker.py      # Price alerts & trends
│   └── utils/                 # Utilities
│       ├── config_loader.py      # YAML config
│       └── logger_setup.py       # Logging setup
├── examples/                  # Example scripts
│   ├── simple_scrape.py          # Basic scraping
│   ├── batch_scrape.py           # Multi-item scraping
│   ├── import_data_to_db.py      # Database import
│   ├── analyze_item_costs.py     # Cost comparison
│   └── find_profit_opportunities.py  # Profit analysis
├── database/
│   └── setup_database.py      # Schema creation
├── data/                      # Data storage
│   ├── raw/                      # Raw HTML cache
│   └── processed/                # JSON/CSV exports
├── tests/                     # Unit tests
├── config.yaml                # Configuration
├── requirements.txt           # Dependencies
└── README.md                  # This file
```

## Installation

### Prerequisites

- Python 3.8 or higher
- pip package manager

### Setup

1. Clone the repository:
```bash
git clone https://github.com/yourusername/FFXI-python-AH-Scrapper.git
cd FFXI-python-AH-Scrapper
```

2. Create a virtual environment (recommended):
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Install Playwright browsers (if using Playwright):
```bash
playwright install chromium
```

5. Copy the environment template:
```bash
cp .env.example .env
```

## Configuration

Edit `config.yaml` to customize the scraper:

```yaml
# Scraper Settings
scraper:
  browser_type: "playwright"  # or "selenium"
  headless: true
  timeout: 30000
  request_delay: 2
  max_retries: 3

# URLs (update with actual FFXI AH endpoints)
urls:
  base_url: "https://www.ffxiah.com"
  item_search: "/browse"
  item_details: "/item/{item_id}"

# Export Settings
export:
  output_dir: "data/processed"
  format: "both"  # "json", "csv", or "both"
  save_raw_html: true
```

## Usage

### Basic Usage

1. Update the configuration file with actual FFXI AH URLs
2. Modify `main.py` to uncomment example code and add your scraping logic
3. Run the scraper:

```bash
python main.py
```

### Example: Scraping a Single Item

```python
from ffxi_ah_scraper.scrapers.playwright_scraper import PlaywrightScraper
from ffxi_ah_scraper.parsers.item_parser import ItemParser
from ffxi_ah_scraper.utils.config_loader import load_config

# Load configuration
config = load_config("config.yaml")

# Initialize scraper
with PlaywrightScraper(config) as scraper:
    # Scrape item page
    html = scraper.scrape_with_retry("https://www.ffxiah.com/item/4096")

    # Parse the data
    parser = ItemParser(html)
    item_data = parser.extract_item_data()

    print(item_data)
```

### Example: Scraping Search Results

```python
from ffxi_ah_scraper.scrapers.playwright_scraper import PlaywrightScraper
from ffxi_ah_scraper.parsers.item_parser import ItemParser
from ffxi_ah_scraper.exporters.json_exporter import JSONExporter

config = load_config("config.yaml")

with PlaywrightScraper(config) as scraper:
    # Get search results
    html = scraper.scrape_with_retry("https://www.ffxiah.com/browse?q=potion")

    parser = ItemParser(html)
    items = parser.extract_search_results()

    # Export to JSON
    exporter = JSONExporter("data/processed")
    exporter.export(items, "search_results")
```

## Customization

### Creating a Custom Parser

Extend the `HTMLParser` class to create custom parsers:

```python
from ffxi_ah_scraper.parsers.html_parser import HTMLParser

class CustomParser(HTMLParser):
    def extract_custom_data(self):
        # Your custom extraction logic
        return self.get_text(".custom-selector")
```

### Creating a Custom Exporter

Extend the `DataExporter` class for custom export formats:

```python
from ffxi_ah_scraper.exporters.data_exporter import DataExporter

class XMLExporter(DataExporter):
    def export(self, data, filename):
        # Your custom export logic
        pass
```

## Output Data Format

### JSON Format

```json
{
  "item_id": "4096",
  "item_name": "Fire Crystal",
  "category": "Crystals",
  "price_data": [
    {
      "server": "Bahamut",
      "price": 1500,
      "stock": 100,
      "seller": "Merchant1"
    }
  ],
  "last_updated": "2025-12-29T12:00:00"
}
```

### CSV Format

```csv
item_id,item_name,category,server,price,stock
4096,Fire Crystal,Crystals,Bahamut,1500,100
```

## Development

### Running Tests

```bash
pytest tests/
```

### Code Formatting

```bash
black src/
```

### Type Checking

```bash
mypy src/
```

## Important Notes

### Legal and Ethical Considerations

- Always respect the website's `robots.txt` file
- Implement appropriate delays between requests to avoid overloading servers
- Review and comply with the website's Terms of Service
- Consider using official APIs if available

### HTML Selectors

The current parser implementations use placeholder CSS selectors. You'll need to:

1. Inspect the actual FFXI AH website's HTML structure
2. Update the selectors in `item_parser.py` to match the actual elements
3. Test the selectors to ensure accurate data extraction

### Browser Drivers

- **Playwright**: Automatically downloads and manages browser binaries
- **Selenium**: May require manual ChromeDriver installation/configuration

## Troubleshooting

### Common Issues

1. **ImportError**: Make sure you're in the virtual environment and dependencies are installed
2. **Browser not found**: Run `playwright install chromium` for Playwright
3. **Timeout errors**: Increase the timeout value in `config.yaml`
4. **Parsing errors**: Check and update CSS selectors for the current website structure

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is provided as-is for educational purposes. Please ensure you comply with all applicable laws and website terms of service when using this tool.

## Disclaimer

This scraper is a tool for data collection and should be used responsibly. The authors are not responsible for misuse or any violations of terms of service. Always verify that your use case complies with the target website's policies and applicable laws.

## Advanced Features

### Profit Analysis System

The profit analyzer helps you identify gil-making opportunities:

```python
from ffxi_ah_scraper.analyzers.profit_analyzer import ProfitAnalyzer
from ffxi_ah_scraper.database.connection import get_session

session = get_session()
analyzer = ProfitAnalyzer(session)

# Find all opportunities
opportunities = analyzer.find_all_opportunities(
    server_name="Asura",
    min_profit=10000,      # Min 10k profit per unit
    min_velocity=0.5,      # At least 0.5 sales/day
    max_investment=500000  # Max 500k investment
)

# Print formatted report
analyzer.print_opportunity_report("Asura", limit=10)

# Find specific types
crafting_ops = analyzer.find_crafting_profits("Asura")
vendor_flips = analyzer.find_vendor_flips("Asura")
```

**Key Features:**
- **Multiple acquisition methods**: Crafting, vendor flips, market arbitrage
- **Smart scoring**: Weighs profit margin, velocity, risk, and effort
- **Detailed metrics**: Profit/unit, daily profit, time to sell, competition
- **Risk assessment**: Low/Medium/High based on market conditions
- **Crafting analysis**: Success rates, material costs, skill requirements

### Price Tracking & Alerts

Monitor price changes and market trends:

```python
from ffxi_ah_scraper.analyzers.price_tracker import PriceTracker

tracker = PriceTracker(session)

# Check for price changes (auto-creates alerts)
alert = tracker.check_price_changes(
    item_id=4096,
    server_name="Asura",
    new_median_price=150000
)

# Get recent alerts
alerts = tracker.get_recent_alerts(hours=24, limit=50)

# Analyze volatility
volatility = tracker.analyze_price_volatility(
    item_id=4096,
    server_name="Asura",
    days=30
)
# Returns: {"volatility": "high", "coefficient_of_variation": 45.2, ...}

# Get trending items
trending = tracker.get_trending_items(
    server_name="Asura",
    change_type="spike",  # or "drop"
    limit=10
)
```

**Alert Types:**
- **Spike**: 25%+ price increase
- **Drop**: 25%+ price decrease
- **Steady**: 10-25% change

### Cost Analysis

Compare all acquisition methods for any item:

```python
from ffxi_ah_scraper.analyzers.cost_analyzer import CostAnalyzer

analyzer = CostAnalyzer(session)

# Analyze all costs for an item
results = analyzer.analyze_all_costs(
    item_id=4096,
    server_name="Asura"
)

# Print formatted comparison
analyzer.print_cost_comparison(item_id=4096, server_name="Asura")
```

**Output Example:**
```
Cost Analysis: Fire Crystal (ID: 4096) on Asura
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Auction House:     1,500 gil ✓ BEST PRICE
Vendor (NPC):      3,000 gil (Seller Name - Zone)
Crafting:          2,200 gil (Alchemy Lv.15, 85% success)
Farm/Quest:        Free (Monster drop: Elementals)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Recommendation: Buy from Auction House
```

### Database Schema

**12 tables** with full relationships:
- `items`: Item master data
- `servers`: Server list
- `market_stats`: Current market conditions
- `price_history`: Historical price data
- `npc_vendors`: NPC sell prices
- `acquisition_costs`: Alternative acquisition methods
- `crafting_recipes`: Recipe data
- `recipe_materials`: Material requirements
- `farming_locations`: Monster drops
- `quest_rewards`: Quest/mission rewards
- `price_alerts`: Auto-generated price alerts
- `scrape_jobs`: Batch processing tracking

**Pre-built Views:**
- `item_market_summary`: Combined item + market data
- `best_acquisition_method`: Cheapest source per item
- `profitable_crafts`: Recipes with positive margins

**Stored Functions:**
- `calculate_profit_margin(item_id, server)`: ROI calculation
- `get_price_trend(item_id, server, days)`: Trend analysis

## Complete Example Workflows

### 1. Find Best Gil-Making Opportunities

```bash
# Import item data
python examples/import_data_to_db.py

# Scrape current prices
python examples/batch_scrape.py

# Find opportunities
python examples/find_profit_opportunities.py
```

### 2. Track Specific Item Prices

```python
# Scrape item periodically and track changes
from ffxi_ah_scraper.scrapers.ffxiah_scraper import FFXIAHScraper
from ffxi_ah_scraper.analyzers.price_tracker import PriceTracker
from ffxi_ah_scraper.database.importers import import_market_data

scraper = FFXIAHScraper()
tracker = PriceTracker(session)

# Scrape current data
data = scraper.scrape_item(item_id=4096)

# Import (auto-creates alerts if price changed)
import_market_data(session, data)

# View alerts
tracker.print_alert_summary(hours=24)
```

### 3. Analyze Market Before Crafting

```python
from ffxi_ah_scraper.analyzers.cost_analyzer import CostAnalyzer

analyzer = CostAnalyzer(session)

# Check if crafting is profitable
result = analyzer.compare_craft_vs_market(
    item_id=4096,
    server_name="Asura"
)

if result["profitable"]:
    print(f"Profit: {result['profit_per_craft']:,} gil")
    print(f"Margin: {result['profit_margin']:.1f}%")
else:
    print("Not profitable - buy from AH instead")
```

## Configuration Files

### config.yaml
```yaml
scraper:
  browser_type: "playwright"
  headless: true
  timeout: 30000
  request_delay: 2
  user_agent_rotation: true

database:
  url: "postgresql://localhost/ffxi_scraper"
  echo: false

analysis:
  default_server: "Asura"
  min_profit_threshold: 10000
  price_alert_threshold: 25.0
```

### .env
```bash
DATABASE_URL=postgresql://user:pass@localhost/ffxi_scraper
DEFAULT_SERVER=Asura
LOG_LEVEL=INFO
```

## Performance Tips

1. **Batch Scraping**: Use `batch_scrape.py` for multiple items (includes rate limiting)
2. **Database Indexes**: Already optimized for common queries
3. **Caching**: Market stats cached per scrape to avoid redundant API calls
4. **Async Support**: Playwright scraper supports concurrent requests

## Troubleshooting

### No Opportunities Found
- Adjust thresholds in profit analyzer (lower min_profit, min_velocity)
- Ensure database has recent market data (run batch_scrape.py)
- Check that vendor/recipe data is imported

### Price Alerts Not Triggering
- Need at least 2 scrapes of same item to detect change
- Threshold is 10% minimum (configurable in PriceTracker)
- Check that market_stats table has historical data

### Cost Comparison Shows "Unknown"
- Item needs vendor, recipe, or farming data imported
- Run full data import: `python examples/import_data_to_db.py`

## Future Enhancements

- [ ] Multi-server arbitrage detection
- [ ] HQ (High Quality) craft profit calculation
- [ ] Real-time WebSocket price monitoring
- [ ] Discord/Slack alert notifications
- [ ] Web dashboard for opportunity tracking
- [ ] Machine learning price prediction
- [ ] API endpoint for external tools

## Support

For issues, questions, or contributions, please open an issue on GitHub.

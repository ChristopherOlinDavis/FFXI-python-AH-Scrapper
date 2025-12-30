# FFXI Auction House Scraper

A comprehensive Python scraper and analyzer for Final Fantasy XI auction house data with PostgreSQL database, cost analysis, and batch processing.

## ✅ All Features Complete!

### Core Scraping
- ✅ **Multi-source scraping**: ffxiah.com + BG Wiki
- ✅ **Parser fixes**: BG Wiki vendor extraction working
- ✅ **Bot evasion**: User agent rotation, automation hiding
- ✅ **Data deduplication**: Server lists cleaned

### Database & Storage
- ✅ **PostgreSQL schema**: 12 tables with relationships
- ✅ **SQLAlchemy models**: Full ORM with type hints
- ✅ **Data importers**: Smart upsert logic
- ✅ **Views & functions**: Pre-built analytics queries

### Analysis Tools
- ✅ **Cost analyzer**: Compare vendor/AH/craft/farm costs
- ✅ **Price tracker**: Detect spikes, drops, trends
- ✅ **Batch processing**: Scrape multiple items efficiently
- ✅ **Volatility analysis**: Track price stability

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt
python -m playwright install chromium

# Setup database
createdb ffxi_scraper
python database/setup_database.py --create

# Run examples
python test_live_scrape.py              # Scrape single item
python examples/import_data_to_db.py    # Import to database
python examples/analyze_item_costs.py   # Cost analysis
python examples/batch_scrape.py         # Batch scrape
```

## Project Complete ✨

All planned features from the original list have been implemented:
1. ✅ Fix parsing (BG Wiki, deduplication, bot evasion)
2. ✅ PostgreSQL database design
3. ✅ Cost comparison analyzer
4. ✅ Batch processing for multiple items
5. ✅ Price change tracking and alerts

See individual files for detailed documentation!

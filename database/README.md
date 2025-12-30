## PostgreSQL Database Setup

Complete PostgreSQL database schema for FFXI AH Scraper with price tracking, acquisition methods, and cost analysis.

### Quick Start

1. **Install PostgreSQL** (if not installed):
```bash
# macOS
brew install postgresql@14
brew services start postgresql@14

# Ubuntu/Debian
sudo apt-get install postgresql postgresql-contrib

# Verify installation
psql --version
```

2. **Install Python dependencies**:
```bash
pip install -r requirements.txt
```

3. **Create database**:
```bash
# Option 1: Using psql directly
createdb ffxi_scraper

# Option 2: Using SQL
psql postgres
CREATE DATABASE ffxi_scraper;
\q
```

4. **Run database setup**:
```bash
# Using Python script (recommended - creates tables via SQLAlchemy)
python database/setup_database.py --create

# Or run SQL file directly
python database/setup_database.py --sql

# Or use psql
psql ffxi_scraper < database/schema.sql
```

### Configuration

Set database connection via environment variable:
```bash
export DATABASE_URL="postgresql://username:password@localhost:5432/ffxi_scraper"
```

Or in `.env` file:
```
DATABASE_URL=postgresql://localhost:5432/ffxi_scraper
```

### Database Schema

**Core Tables:**
- `items` - Master item catalog
- `price_history` - Time series price data
- `market_stats` - Current market statistics per server

**Acquisition Methods:**
- `npc_vendors` - NPC vendor locations and prices
- `monster_drops` - Monster drop sources
- `quest_rewards` - Quest/mission rewards
- `crafting_recipes` - Crafting recipes
- `recipe_materials` - Recipe ingredients

**Analysis:**
- `acquisition_costs` - Cost comparison between methods
- `price_alerts` - Price change notifications
- `scrape_history` - Scraping activity log

### Usage Examples

**Import scraped data:**
```python
from ffxi_ah_scraper.database import DatabaseManager
from ffxi_ah_scraper.database.importers import DataImporter

# Initialize database
db_manager = DatabaseManager()
db_manager.init_engine()

# Import data
with db_manager.get_session() as session:
    importer = DataImporter(session)
    stats = importer.import_from_json_files(
        ffxiah_file="data/processed/item.json",
        wiki_file="data/processed/item_wiki.json"
    )
```

**Query data:**
```python
from ffxi_ah_scraper.database import Item, MarketStats, NPCVendor

with db_manager.get_session() as session:
    # Get item with vendors
    item = session.query(Item).filter_by(name="Warrior Die").first()

    # Get market stats for all servers
    stats = session.query(MarketStats).filter_by(item_id=item.item_id).all()

    # Find cheapest vendor
    vendor = session.query(NPCVendor).filter_by(
        item_id=item.item_id
    ).order_by(NPCVendor.price).first()
```

**Using views:**
```sql
-- Latest prices across all servers
SELECT * FROM v_latest_prices WHERE item_name = 'Warrior Die';

-- Best acquisition methods
SELECT * FROM v_best_acquisition ORDER BY cost_savings DESC LIMIT 10;

-- Items with multiple acquisition methods
SELECT * FROM v_item_acquisition_summary WHERE vendor_count > 0;
```

### Database Management

**Drop and recreate:**
```bash
python database/setup_database.py --reset
```

**View tables:**
```bash
psql ffxi_scraper
\dt                    # List tables
\d items              # Describe items table
\dv                   # List views
```

**Backup/Restore:**
```bash
# Backup
pg_dump ffxi_scraper > backup.sql

# Restore
psql ffxi_scraper < backup.sql
```

### Performance Tips

1. **Indexes** - Already created on foreign keys and common query columns
2. **Connection pooling** - Configured in DatabaseManager (default: 5 connections)
3. **Batch inserts** - Use `session.bulk_insert_mappings()` for large imports
4. **Partitioning** - Consider partitioning `price_history` by date for large datasets

### Schema Design Highlights

- **Normalized structure** - Separate tables for each acquisition method
- **Time series support** - Price history with proper timestamps
- **Cost analysis** - Pre-calculated acquisition costs per server
- **Audit trail** - Scrape history and verification timestamps
- **Views for common queries** - Pre-built views for frequent use cases
- **Cascading deletes** - Clean up related data automatically
- **Flexible vendor data** - Supports multiple vendors per item

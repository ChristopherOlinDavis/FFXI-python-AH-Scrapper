# FFXI AH Scraper - Quick Start Guide

## 📦 What This Does

Scrapes FFXI auction house prices and compares them with vendor prices to help you save gil.

**Output Format:** Clean JSON with AH prices and vendor prices side-by-side.

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Scrape Items

```bash
# Scrape White Mage spells on Bahamut server
python3 scrape_items.py whm_spells --server Bahamut

# Scrape first 10 items only (for testing)
python3 scrape_items.py whm_spells --server Bahamut --limit 10

# Scrape on a different server
python3 scrape_items.py whm_spells --server Asura
```

### 3. View Results

Results are saved to `data/processed/{item_set}_{server}.json`

**Example output:**
```json
{
  "item_id": 4607,
  "item_name": "Cure",
  "level": "1",
  "server": "Bahamut",
  
  "ah_median_price": 5000,
  "ah_stock": 12,
  "ah_velocity": 2.3,
  
  "vendor_price": 120,
  "vendor_npc": "Regine",
  "vendor_zone": "N. San d'Oria",
  
  "best_source": "vendor",
  "savings_gil": 4880,
  "savings_percent": 97.6
}
```

## 📊 Available Item Sets

Item sets are defined in `data/item_sets/`:
- `whm_spells.txt` - White Mage spells (69 items)
- More sets can be added following the same format

## 🎯 Output Data Format

Each scraped item includes:

**Auction House Data:**
- `ah_median_price` - Median AH price (most reliable)
- `ah_stock` - Current stock available
- `ah_velocity` - Sales per day

**Vendor Data:**
- `vendor_price` - NPC vendor price
- `vendor_npc` - NPC name
- `vendor_zone` - Zone location

**Analysis:**
- `best_source` - "ah" or "vendor"
- `savings_gil` - How much you save
- `savings_percent` - Savings percentage

## 🏗️ Project Structure

```
.
├── scrape_items.py          # Main scraper (USE THIS)
├── data/
│   ├── item_sets/           # Item lists to scrape
│   └── processed/           # Output JSON files
├── src/                     # Library code (for advanced use)
└── examples/                # Example scripts (reference only)
```

## 📈 Performance

- **Speed:** ~1.5s per item
- **69 WHM spells:** ~2 minutes
- **Rate limiting:** 1 second between requests (be nice to the server!)

## 💡 Tips

1. **Start small:** Use `--limit 5` to test before scraping everything
2. **Check output:** Results in `data/processed/` folder
3. **Vendor data:** Currently limited to common spells (expanding soon)
4. **Multiple servers:** Run scraper once per server

## 🔧 Troubleshooting

**No AH prices showing?**
- HTML parsing may need updates (ffxiah.com changes their layout)
- Check `data/processed/` files to see what was captured

**Vendor prices missing?**
- Only common items have vendor data currently
- You can add more in `get_vendor_data()` function

## 🎯 Next Steps

1. **Expand vendor database:** Add more NPC price data
2. **Multi-server scraping:** Scrape all 16 servers in parallel
3. **Price history:** Track prices over time
4. **Web API:** Expose data via REST API

## 📝 Adding New Item Sets

Create a file in `data/item_sets/` with format:
```
item_id,item_name,metadata
4607,Cure,1
4608,Cure II,11
```

Then scrape it:
```bash
python3 scrape_items.py your_set_name --server Bahamut
```

---

**For full documentation, see [README.md](README.md)**

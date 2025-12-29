# FFXI Item Acquisition & Cost Analysis Guide

This guide explains how to use the extended features for scraping item acquisition data and analyzing costs.

## Features

### 1. Enhanced ffxiah.com Parsing

The scraper now extracts additional data from ffxiah.com:

- **Vendor/NPC Prices**: NPCs that sell the item, their locations, and prices
- **External Wiki Links**: URLs to BG Wiki, FFXIclopedia, and FFXIDB

Example:
```python
from ffxi_ah_scraper.parsers.item_parser import ItemParser

parser = ItemParser(html)
item_data = parser.extract_item_data()

# Access vendor prices
for vendor in item_data['vendor_prices']:
    print(f"{vendor['npc_name']} in {vendor['zone']}: {vendor['price']:,} gil")

# Access wiki links
print("BG Wiki:", item_data['external_links']['bg_wiki'])
print("FFXIclopedia:", item_data['external_links']['ffxiclopedia'])
```

### 2. Wiki Data Scraping

The `WikiParser` extracts comprehensive acquisition information from both BG Wiki and FFXIclopedia:

#### Acquisition Methods Extracted:

1. **General Obtainment**: How the item can be obtained (general list)
2. **Crafting Recipes**:
   - Craft type (Goldsmithing, Alchemy, etc.)
   - Skill level required
   - Materials needed
   - Crystal required
   - Yield amount

3. **NPC Vendors**:
   - Vendor name
   - Location/zone
   - Price

4. **Monster Drops**:
   - Monster name
   - Location
   - Drop rate (when available)

5. **Quest Rewards**:
   - Quest name
   - Requirements

Example:
```python
from ffxi_ah_scraper.parsers.wiki_parser import WikiParser
from ffxi_ah_scraper.scrapers.playwright_scraper import PlaywrightScraper

config = load_config("config.yaml")

with PlaywrightScraper(config) as scraper:
    # Scrape BG Wiki
    html = scraper.scrape_with_retry("https://www.bg-wiki.com/bg/Warrior_Die")
    parser = WikiParser(html, wiki_type="bg_wiki")
    data = parser.extract_acquisition_data()

    # Check if craftable
    if data['crafted_from']['is_craftable']:
        print(f"Craft Type: {data['crafted_from']['craft_type']}")
        print("Materials:")
        for material in data['crafted_from']['materials']:
            print(f"  - {material}")
```

### 3. Wiki Data Comparison

The `WikiComparator` compares data from multiple wiki sources and identifies discrepancies:

```python
from ffxi_ah_scraper.utils.wiki_comparator import WikiComparator

comparator = WikiComparator()
comparison = comparator.compare_acquisition_data(bg_wiki_data, ffxiclopedia_data)

# Check confidence
print(f"Data Confidence: {comparison['confidence']}")  # high/medium/low

# Review differences
for diff in comparison['differences_found']:
    print(f"Difference in: {diff['field']}")
    if 'only_in_bg_wiki' in diff:
        print(f"  Only in BG Wiki: {diff['only_in_bg_wiki']}")
    if 'only_in_ffxiclopedia' in diff:
        print(f"  Only in FFXIclopedia: {diff['only_in_ffxiclopedia']}")

# Use merged data (combines info from both sources)
merged = comparison['merged_data']
```

### 4. Cost Analysis

The system provides comprehensive cost analysis:

- **Market Prices**: Median, min, max, average from ffxiah.com
- **Vendor Prices**: NPC purchase options
- **Crafting Costs**: Material costs (when material prices are available)
- **Acquisition Effort**: Drop rates and farming locations

## Complete Workflow Example

See `examples/scrape_with_wiki_data.py` for a complete example that:

1. Scrapes market data from ffxiah.com
2. Extracts vendor prices and wiki links
3. Scrapes both BG Wiki and FFXIclopedia
4. Compares the wiki data
5. Generates a comprehensive cost report

Run it with:
```bash
python examples/scrape_with_wiki_data.py
```

## Output Example

```
==================================================================
ITEM ACQUISITION & COST REPORT: Warrior Die
==================================================================

MARKET DATA (ffxiah.com)
------------------------------------------------------------------
  Median Price: 50,000 gil
  Price Range: 10,000 - 70,000 gil
  Current Stock: 1
  Sales Rate: Slow
  Sales/Day: 0.25 transactions

VENDOR PRICES
------------------------------------------------------------------
  Chayaya (Bearclaw Pinnacle): 68,000 gil

ACQUISITION METHODS
------------------------------------------------------------------
  Craftable: NO

  Dropped By: (3 sources)
    - Dynamis - Beaucedine (Rare drop)
    - Limbus (Omega reward)
    - Einherjar (Boss drop)

  Quest Rewards:
    - A Crystalline Prophecy Mission 3-1

WIKI DATA COMPARISON
------------------------------------------------------------------
  Differences Found: 0
  Data Confidence: HIGH

==================================================================
```

## Data Structure

The complete item data structure:

```json
{
  "item_id": "5477",
  "item_name": "Warrior Die",
  "category": "Dice",
  "description": "...",
  "price_data": [...],
  "stock_data": {...},
  "vendor_prices": [
    {
      "npc_name": "Chayaya",
      "zone": "Bearclaw Pinnacle",
      "price": 68000
    }
  ],
  "external_links": {
    "bg_wiki": "https://www.bg-wiki.com/bg/Warrior_Die",
    "ffxiclopedia": "https://ffxiclopedia.fandom.com/wiki/Warrior_Die",
    "ffxidb": "https://ffxidb.com/items/5477"
  },
  "acquisition_data": {
    "obtained_from": ["Dropped by monsters", "Quest reward"],
    "crafted_from": {
      "is_craftable": false,
      "craft_type": null,
      "materials": []
    },
    "purchased_from": [...],
    "dropped_by": [...],
    "quest_reward": [...]
  },
  "wiki_comparison": {
    "differences_found": 0,
    "confidence": "high",
    "details": []
  }
}
```

## Configuration

Add wiki scraping settings to `config.yaml`:

```yaml
wiki:
  # Enable wiki scraping
  enabled: true

  # Which wikis to scrape
  sources:
    - bg_wiki
    - ffxiclopedia

  # Timeout for wiki page loads (ms)
  timeout: 30000

  # Delay between wiki requests (seconds)
  request_delay: 3
```

## Best Practices

1. **Respect Rate Limits**: Use appropriate delays between requests
2. **Cache Wiki Data**: Store wiki data locally to avoid repeated scraping
3. **Review Differences**: Always check wiki comparison reports for discrepancies
4. **Verify Prices**: Market prices change frequently - use recent data
5. **Test First**: Use the local HTML parsing examples before live scraping

## Troubleshooting

### Wiki Parsing Returns Empty Data

- Wiki structure may have changed
- Item may not have a wiki page
- CSS selectors may need updating

### Comparison Shows Many Differences

- Wikis may have different levels of detail
- One wiki may be more up-to-date
- Check the comparison report details

### Vendor Prices Not Found

- Item may not be sold by NPCs
- Check the HTML structure matches expectations

## Future Enhancements

- [ ] Automatic material cost calculation for crafted items
- [ ] Price trend analysis over time
- [ ] Best acquisition method recommendation
- [ ] Multi-item batch processing
- [ ] Database storage for historical data

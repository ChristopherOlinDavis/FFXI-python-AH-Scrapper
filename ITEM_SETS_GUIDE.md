# Item Sets - Complete Guide

Answer the question: **"Where should I get this item?"** for entire categories.

## Quick Start

```bash
# 1. Build item set from ffxiah category
python examples/build_item_sets.py --category white_magic

# 2. Scrape acquisition data for all items
python examples/scrape_item_set.py white_magic --server Asura

# 3. Get comprehensive JSON output
# → data/processed/white_magic_acquisition.json
```

## Complete Workflow

### Step 1: Build Item Sets

Auto-generate curated lists from ffxiah browse categories:

```bash
# Build popular sets (WHM, BLM, Ninja tools, etc.)
python examples/build_item_sets.py --popular

# Build specific category
python examples/build_item_sets.py --category white_magic

# Build all categories
python examples/build_item_sets.py --all
```

**Output:** `data/item_sets/white_magic.txt` (and `.json`)

### Step 2: Scrape Acquisition Data

Get comprehensive cost analysis for all items in the set:

```bash
# Analyze entire set
python examples/scrape_item_set.py white_magic

# Custom server
python examples/scrape_item_set.py white_magic --server Bahamut

# Custom output
python examples/scrape_item_set.py white_magic --output my_data.json
```

**Output:** `data/processed/white_magic_acquisition.json`

### Step 3: Use the Data

Import the JSON into your app table:

```python
import json

# Load comprehensive acquisition data
with open('data/processed/white_magic_acquisition.json') as f:
    spells = json.load(f)

# Display in your app
for spell in spells:
    print(f"{spell['item_name']:30s} → {spell['best_method']:15s} @ {spell['best_price']:>8,} gil")
```

**Example Output:**
```
Cure                           → vendor          @      120 gil
Cure II                        → vendor          @    1,440 gil
Cure III                       → auction_house   @   15,000 gil
Protect                        → vendor          @      180 gil
Shell                          → vendor          @      540 gil
Raise                          → quest           @        0 gil
Teleport-Holla                 → auction_house   @   45,000 gil
```

## Available Categories

### Magic (Most Useful!)
- `white_magic` - All WHM spells
- `black_magic` - All BLM spells
- `red_magic` - All RDM spells
- `blue_magic` - All BLU spells
- `bard_songs` - All BRD songs
- `ninjutsu` - All NIN spells
- `summoning` - All SMN spells
- `geomancy` - All GEO spells
- `trust_magic` - All Trust NPCs

### Job Tools
- `ninja_tools` - Shihei, Tsurara, Uchitake, etc.
- `universal_tools` - Silent Oil, Prism Powder, etc.

### Consumables
- `medicines` - Potions, antidotes, echo drops, etc.
- `food_meals` - All food items
- `fish_sushi` - Sushi items
- `sweets` - Desserts and sweets
- `drinks` - Beverages

### Crafting Materials
- `crystals` - All 8 crystal types
- `ingredients` - Cooking ingredients
- `fish` - Fish for cooking
- `meat_eggs` - Meat and eggs
- `vegetables` - Vegetables
- `fruit_seeds` - Fruits and seeds
- `seafood` - Seafood items
- `seasonings` - Spices and seasonings

### Special
- `currency` - Ancient currency, byne bills, etc.
- `cards` - Card items
- `furnishings` - Furniture

## Output Data Structure

Each item includes:

```json
{
  "item_id": 4607,
  "item_name": "Cure",
  "metadata": "level_1",
  "server": "Asura",

  "acquisition_methods": {
    "auction_house": {
      "price": 5000,
      "stock": 12,
      "velocity": 2.3,
      "last_updated": "2025-12-30"
    },
    "vendors": [
      {
        "npc": "Regine",
        "zone": "Northern San d'Oria",
        "price": 120
      }
    ],
    "crafting": {
      "craft_type": "Alchemy",
      "skill_level": 25,
      "material_cost": 3000,
      "total_cost": 3200
    },
    "farming": [
      {
        "zone": "Valkurm Dunes",
        "mob": "Damselfly",
        "drop_rate": "15%"
      }
    ],
    "quests": [
      {
        "quest": "The Healing Light",
        "zone": "San d'Oria",
        "reward_type": "reward"
      }
    ]
  },

  "best_method": "vendor",
  "best_price": 120,
  "recommendation": "Buy from NPC vendor - 98% cheaper than AH"
}
```

## Use Cases

### 1. Job Leveling Guide
**Question:** "Where do I get all WHM spells for leveling 1-99?"

```bash
python examples/scrape_item_set.py white_magic
# Shows vendor spells vs. quest rewards vs. AH-only
```

### 2. Gil Efficiency
**Question:** "Which spells should I buy from vendors vs. AH?"

```python
# Load data
spells = json.load(open('data/processed/white_magic_acquisition.json'))

# Find vendor bargains
for spell in spells:
    if spell['best_method'] == 'vendor':
        print(f"BUY FROM NPC: {spell['item_name']} - {spell['best_price']} gil")
```

### 3. Shopping List
**Question:** "What's the cheapest way to get everything I need?"

```python
# Calculate total cost
vendor_spells = [s for s in spells if s['best_method'] == 'vendor']
ah_spells = [s for s in spells if s['best_method'] == 'auction_house']

vendor_cost = sum(s['best_price'] for s in vendor_spells)
ah_cost = sum(s['best_price'] for s in ah_spells)

print(f"Vendor shopping: {len(vendor_spells)} spells = {vendor_cost:,} gil")
print(f"AH shopping: {len(ah_spells)} spells = {ah_cost:,} gil")
print(f"Total: {vendor_cost + ah_cost:,} gil")
```

### 4. Price Tracking
**Question:** "Which expensive spells should I watch for price drops?"

```python
# Find expensive AH-only spells
expensive = [s for s in spells
             if s['best_method'] == 'auction_house'
             and s['best_price'] > 50000]

# Add to watch list
for spell in expensive:
    watch_list.add_item(
        item_id=spell['item_id'],
        max_price=spell['best_price'] * 0.8,  # 20% discount target
        notes=f"Expensive spell - watch for deals"
    )
```

## Advanced: Custom Sets

Create your own item sets manually:

```bash
# Create data/item_sets/my_custom_set.txt
4607,Cure,level_1
4608,Cure II,level_11
...

# Scrape it
python examples/scrape_item_set.py my_custom_set
```

## Tips

1. **Vendor vs. AH**: Many low-level spells are WAY cheaper from vendors
2. **Quest Rewards**: Some spells are FREE from quests - check "quests" field
3. **Price Trends**: Run periodically to track price changes
4. **Server Differences**: Prices vary wildly between servers
5. **Stock Availability**: Check "stock" field - low stock = hard to buy

## Integration Examples

### SQLite App Table

```python
import sqlite3
import json

# Load data
spells = json.load(open('data/processed/white_magic_acquisition.json'))

# Create table
conn = sqlite3.connect('myapp.db')
c = conn.cursor()
c.execute('''CREATE TABLE spells (
    item_id INTEGER PRIMARY KEY,
    name TEXT,
    best_source TEXT,
    best_price INTEGER,
    vendor_npc TEXT,
    vendor_zone TEXT,
    ah_price INTEGER,
    ah_stock INTEGER
)''')

# Insert data
for spell in spells:
    vendor = spell['acquisition_methods'].get('vendors', [{}])[0]
    ah = spell['acquisition_methods'].get('auction_house', {})

    c.execute('''INSERT INTO spells VALUES (?, ?, ?, ?, ?, ?, ?, ?)''', (
        spell['item_id'],
        spell['item_name'],
        spell['best_method'],
        spell['best_price'],
        vendor.get('npc'),
        vendor.get('zone'),
        ah.get('price'),
        ah.get('stock')
    ))

conn.commit()
```

### Web API

```python
from flask import Flask, jsonify
import json

app = Flask(__name__)

# Load data
with open('data/processed/white_magic_acquisition.json') as f:
    SPELLS = {s['item_id']: s for s in json.load(f)}

@app.route('/spell/<int:item_id>')
def get_spell(item_id):
    spell = SPELLS.get(item_id)
    if not spell:
        return jsonify({'error': 'Spell not found'}), 404
    return jsonify(spell)

@app.route('/spells/vendor')
def vendor_spells():
    vendor = [s for s in SPELLS.values() if s['best_method'] == 'vendor']
    return jsonify(vendor)
```

## Summary

This system gives you **comprehensive acquisition data** for entire categories:

1. **Build item sets** from ffxiah categories (auto-generated lists)
2. **Scrape acquisition data** (AH, vendor, craft, farm, quest)
3. **Get JSON output** ready for your app
4. **Answer:** "Where should I get this item?" for hundreds of items at once

Perfect for building shopping lists, leveling guides, and cost-optimization tools!

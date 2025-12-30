# Item Sets

Curated lists of items organized by purpose. Use these with `scrape_item_set.py` to generate comprehensive acquisition data.

## Available Sets

### Magic Spells
- **whm_spells.txt** - All White Mage spells (Cure, Protect, Raise, etc.)
- **blm_spells.txt** - All Black Mage spells (Fire, Blizzard, etc.) *(coming soon)*
- **rdm_spells.txt** - All Red Mage spells *(coming soon)*

### Job Specific
- **cor_dice.txt** - Corsair Phantom Roll dice (all 22 dice)
- **nin_tools.txt** - Ninja tools (Shihei, Tsurara, etc.) *(coming soon)*
- **brd_instruments.txt** - Bard instruments *(coming soon)*

### Consumables
- **food_attack.txt** - Attack food *(coming soon)*
- **food_accuracy.txt** - Accuracy food *(coming soon)*
- **medicines.txt** - Potions, remedies, status cures *(coming soon)*

### Crafting Materials
- **synth_crystals.txt** - All 8 crystal types
- **cooking_basics.txt** - Common cooking ingredients *(coming soon)*
- **alchemy_basics.txt** - Common alchemy ingredients *(coming soon)*

### REMA Materials
- **relic_currency.txt** - 100-byne bills, Ancient currency, etc.
- **mythic_materials.txt** - Alexandrite, Beitetsu, etc.
- **empyrean_materials.txt** - Heavy Metal, Riftborn Boulder, etc.

## Format

Each file uses CSV format:
```
# Comments start with #
item_id,item_name,optional_metadata
4607,Cure,level_1
4608,Cure II,level_11
```

## Usage

### Basic Usage
```bash
# Analyze WHM spells on Asura
python examples/scrape_item_set.py whm_spells --server Asura

# Output goes to: data/processed/whm_spells_acquisition.json
```

### Custom Output
```bash
# Specify custom output file
python examples/scrape_item_set.py whm_spells --output my_whm_data.json
```

### From URL
```bash
# Scrape directly from ffxiah category (coming soon)
python examples/scrape_item_set.py --url "https://www.ffxiah.com/browse/28/white-magic"
```

## Output Format

The script generates JSON with complete acquisition data:

```json
[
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
        "last_updated": "2025-12-30 10:15:00"
      },
      "vendors": [
        {
          "npc": "Regine",
          "zone": "Northern San d'Oria",
          "price": 120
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
  },
  ...
]
```

## Import to App

Use the JSON directly in your application:

```python
import json

# Load the data
with open('data/processed/whm_spells_acquisition.json') as f:
    whm_spells = json.load(f)

# Find best way to get each spell
for spell in whm_spells:
    print(f"{spell['item_name']}: {spell['best_method']} @ {spell['best_price']} gil")
```

## Creating New Sets

1. Create a new `.txt` file in this directory
2. Add items in CSV format (item_id, name, optional metadata)
3. Run the scraper: `python examples/scrape_item_set.py your_set_name`

### Finding Item IDs

- Browse ffxiah.com categories: https://www.ffxiah.com/browse
- Search for specific items: https://www.ffxiah.com/search
- Item URL format: https://www.ffxiah.com/item/{item_id}

## ffxiah Browse Categories

Common category URLs (use with `--url` flag once implemented):

- **White Magic**: https://www.ffxiah.com/browse/28/white-magic
- **Black Magic**: https://www.ffxiah.com/browse/27/black-magic
- **Red Magic**: https://www.ffxiah.com/browse/29/red-magic
- **Bard Songs**: https://www.ffxiah.com/browse/34/bard-songs
- **Ninja Tools**: https://www.ffxiah.com/browse/36/ninja-tools
- **Medicines**: https://www.ffxiah.com/browse/44/medicines
- **Food**: https://www.ffxiah.com/browse/54/food-meals
- **Crystals**: https://www.ffxiah.com/browse/56/crystals

See full list: https://www.ffxiah.com/browse

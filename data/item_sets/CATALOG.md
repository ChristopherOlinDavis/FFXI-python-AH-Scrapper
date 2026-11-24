# Complete Item Set Catalog

This catalog defines ALL item sets to be scraped for comprehensive market coverage.

## Coverage Goal: 10,000+ Items

### Priority 1: Magic & Consumables (Week 1)
**Target: 1,500 items across all servers**

- ✅ `whm_spells.txt` - White Mage (60+ spells)
- ⏳ `blm_spells.txt` - Black Mage (60+ spells)
- ⏳ `rdm_spells.txt` - Red Mage (50+ spells)
- ⏳ `blu_spells.txt` - Blue Mage (100+ spells)
- ⏳ `brd_songs.txt` - Bard (30+ songs)
- ⏳ `nin_jutsu.txt` - Ninjutsu (30+ spells)
- ⏳ `smn_spells.txt` - Summoning (20+ spells)
- ⏳ `geo_spells.txt` - Geomancy (30+ spells)
- ⏳ `trust_magic.txt` - Trusts (100+ NPCs)
- ⏳ `medicines.txt` - Potions, remedies (100+ items)
- ⏳ `food_meals.txt` - All food (200+ items)
- ⏳ `crystals.txt` - 8 crystals + clusters
- ⏳ `ninja_tools.txt` - Shihei, tools (20+ items)

### Priority 2: Equipment & Materials (Week 2-3)
**Target: 5,000 items**

**Weapons:**
- ⏳ `weapons_great_swords.txt`
- ⏳ `weapons_swords.txt`
- ⏳ `weapons_daggers.txt`
- ⏳ `weapons_staves.txt`
- ⏳ `weapons_clubs.txt`
- ⏳ `weapons_katana.txt`
- ⏳ `weapons_bows.txt`
- ⏳ `weapons_polearms.txt`
- ⏳ `weapons_hand_to_hand.txt`

**Armor:**
- ⏳ `armor_head.txt`
- ⏳ `armor_body.txt`
- ⏳ `armor_hands.txt`
- ⏳ `armor_legs.txt`
- ⏳ `armor_feet.txt`
- ⏳ `armor_back.txt`
- ⏳ `armor_waist.txt`
- ⏳ `armor_neck.txt`
- ⏳ `armor_rings.txt`
- ⏳ `armor_earrings.txt`

**Crafting Materials:**
- ⏳ `ingredients_cooking.txt` (300+items)
- ⏳ `ingredients_alchemy.txt`
- ⏳ `ingredients_smithing.txt`
- ⏳ `ingredients_goldsmithing.txt`
- ⏳ `ingredients_clothcraft.txt`
- ⏳ `ingredients_leathercraft.txt`
- ⏳ `ingredients_bonecraft.txt`
- ⏳ `ingredients_woodworking.txt`
- ⏳ `fish.txt` (200+ fish)
- ⏳ `vegetables.txt`
- ⏳ `meat_eggs.txt`
- ⏳ `seasonings.txt`

### Priority 3: Special Items (Month 1)
**Target: 3,000+ items**

**Currency & REMA:**
- ⏳ `currency_ancient.txt` - 100-byne bills, etc.
- ⏳ `relic_materials.txt` - Relic weapon materials
- ⏳ `mythic_materials.txt` - Alexandrite, Beitetsu, etc.
- ⏳ `empyrean_materials.txt` - Heavy Metal, etc.
- ⏳ `aeonic_materials.txt`

**Special:**
- ⏳ `furnishings.txt`
- ⏳ `cards.txt`
- ⏳ `scrolls_ability.txt` - Job ability scrolls
- ⏳ `grimoires.txt`
- ⏳ `books_manuals.txt`

## Scraping Strategy

### Phase 1: Auto-Generate from ffxiah Categories
```bash
# Build all item sets automatically
python examples/build_item_sets.py --all

# This creates .txt files for each category
```

### Phase 2: Manual Curation
- Review auto-generated lists
- Add missing items
- Categorize by priority
- Add metadata (level, jobs, etc.)

### Phase 3: Multi-Server Scraping
```bash
# Scrape Priority 1 items across all servers
for set in whm_spells blm_spells rdm_spells medicines food_meals; do
    python cron/multi_server_scraper.py $set --workers 8
done
```

## Output Structure

Each item set generates:
```
data/processed/
├── whm_spells_all_servers.json    # Combined results
├── whm_spells_asura.json          # Per-server files
├── whm_spells_bahamut.json
├── whm_spells_carbuncle.json
└── ...
```

## Cron Schedule (Production)

```cron
# Priority 1 items (every 15 minutes)
*/15 * * * * python cron/multi_server_scraper.py whm_spells
*/15 * * * * python cron/multi_server_scraper.py blm_spells
*/15 * * * * python cron/multi_server_scraper.py medicines
*/15 * * * * python cron/multi_server_scraper.py food_meals
*/15 * * * * python cron/multi_server_scraper.py crystals

# Priority 2 items (hourly)
0 * * * * python cron/multi_server_scraper.py rdm_spells
0 * * * * python cron/multi_server_scraper.py ninja_tools
0 * * * * python cron/multi_server_scraper.py ingredients_cooking

# Priority 3 items (every 6 hours)
0 */6 * * * python cron/multi_server_scraper.py currency_ancient
0 */6 * * * python cron/multi_server_scraper.py relic_materials
```

## Data Volume Estimates

**Storage Requirements:**
- 10,000 items × 16 servers = 160,000 records per scrape cycle
- Average record size: ~2KB
- Per cycle: ~320MB
- Daily (with hourly scrapes): ~7.7GB/day
- Monthly: ~230GB/month
- **With compression: ~50GB/month**

**Database Size (1 year):**
- Price snapshots: ~600GB (with daily aggregation)
- Item catalog: ~20MB
- Metadata: ~5GB
- **Total: ~650GB/year**

## Next Steps

1. Auto-generate all category item sets
2. Manually curate priority lists
3. Test multi-server scraping on Priority 1
4. Deploy to server with cron jobs
5. Build API on top of data
6. Launch mobile app

**Goal: Complete coverage in 4 weeks**

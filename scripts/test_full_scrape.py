#!/usr/bin/env python3
"""
Full WHM Spell Scrape - Bahamut Server
Scrapes all 69 White Mage spells from the item set
"""

import json
import requests
from pathlib import Path
from time import time, sleep
from loguru import logger


def load_whm_spells():
    """Load WHM spell list from file"""
    spell_file = Path("data/item_sets/whm_spells.txt")
    
    if not spell_file.exists():
        logger.error(f"Spell file not found: {spell_file}")
        return []
    
    spells = []
    with open(spell_file) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            
            parts = line.split(",")
            if len(parts) >= 2:
                spells.append({
                    "item_id": int(parts[0]),
                    "item_name": parts[1],
                    "level": parts[2] if len(parts) > 2 else "unknown"
                })
    
    return spells


def scrape_item(item_id: int, item_name: str, server: str):
    """Scrape single item from ffxiah"""
    url = f"https://www.ffxiah.com/item/{item_id}/{server}"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
    }
    
    start_time = time()
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        duration = time() - start_time
        
        if response.status_code == 200:
            return {
                "item_id": item_id,
                "item_name": item_name,
                "server": server,
                "url": url,
                "html_size": len(response.text),
                "html_content": response.text,  # Save for parsing
                "scrape_time": round(duration, 2),
                "status": "success"
            }, True
        else:
            logger.warning(f"  ⚠ {item_name:30s} | HTTP {response.status_code}")
            return None, False
            
    except Exception as e:
        duration = time() - start_time
        logger.error(f"  ✗ {item_name:30s} | Error: {str(e)[:40]}")
        return None, False


def main():
    server = "Bahamut"
    
    logger.info("=" * 80)
    logger.info("🔮 FULL WHITE MAGE SPELL SCRAPE - BAHAMUT SERVER")
    logger.info("=" * 80)
    
    # Load spells
    spells = load_whm_spells()
    
    if not spells:
        logger.error("No spells loaded!")
        return
    
    logger.info(f"Loaded {len(spells)} WHM spells from item set")
    logger.info(f"Server: {server}")
    logger.info(f"Starting scrape...\n")
    
    results = []
    successful = 0
    failed = 0
    total_start = time()
    
    # Scrape each spell
    for idx, spell in enumerate(spells, 1):
        # Progress indicator
        pct = (idx / len(spells)) * 100
        logger.info(f"[{idx:2d}/{len(spells)}] ({pct:5.1f}%) {spell['item_name']:30s} (Lv.{spell['level']})")
        
        data, success = scrape_item(spell['item_id'], spell['item_name'], server)
        
        if success and data:
            results.append(data)
            successful += 1
            logger.success(f"        ✓ {data['scrape_time']:.2f}s | {data['html_size']:>8,} bytes")
        else:
            failed += 1
        
        # Rate limiting (1 second between requests)
        if idx < len(spells):
            sleep(1)
        
        # Progress update every 10 items
        if idx % 10 == 0:
            elapsed = time() - total_start
            avg_time = elapsed / idx
            remaining = (len(spells) - idx) * avg_time
            logger.info(f"        Progress: {idx}/{len(spells)} | Est. remaining: {remaining/60:.1f} min\n")
    
    total_duration = time() - total_start
    
    # Summary
    logger.info("\n" + "=" * 80)
    logger.info("📊 SCRAPE COMPLETE")
    logger.info("=" * 80)
    logger.info(f"Total time: {total_duration:.1f}s ({total_duration/60:.2f} minutes)")
    logger.info(f"Successful: {successful}/{len(spells)} ({successful/len(spells)*100:.1f}%)")
    logger.info(f"Failed: {failed}")
    logger.info(f"Average per spell: {total_duration/successful:.2f}s")
    
    # Save full results with HTML
    output_file = Path("data/processed/whm_spells_bahamut_full.json")
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, 'w') as f:
        json.dump({
            "server": server,
            "spell_set": "white_mage",
            "scraped_at": "2025-12-30",
            "total_spells": len(spells),
            "successful": successful,
            "failed": failed,
            "total_duration_seconds": round(total_duration, 2),
            "average_time_per_spell": round(total_duration / successful, 2) if successful > 0 else 0,
            "results": results
        }, f, indent=2)
    
    logger.success(f"\n✅ Full results saved to: {output_file}")
    logger.info(f"   File size: {output_file.stat().st_size / 1024 / 1024:.2f} MB")
    
    # Save summary (without HTML) for quick reference
    summary_file = Path("data/processed/whm_spells_bahamut_summary.json")
    
    summary_results = []
    for r in results:
        summary_results.append({
            "item_id": r["item_id"],
            "item_name": r["item_name"],
            "url": r["url"],
            "html_size": r["html_size"],
            "scrape_time": r["scrape_time"]
        })
    
    with open(summary_file, 'w') as f:
        json.dump({
            "server": server,
            "spell_set": "white_mage",
            "total_spells": len(spells),
            "successful": successful,
            "duration_minutes": round(total_duration / 60, 2),
            "results": summary_results
        }, f, indent=2)
    
    logger.success(f"✅ Summary saved to: {summary_file}")
    
    # Show sample spells
    logger.info("\n" + "=" * 80)
    logger.info("📄 SAMPLE RESULTS (First 3 Spells)")
    logger.info("=" * 80)
    
    for i in range(min(3, len(summary_results))):
        spell = summary_results[i]
        logger.info(f"\n{i+1}. {spell['item_name']}")
        logger.info(f"   URL: {spell['url']}")
        logger.info(f"   HTML Size: {spell['html_size']:,} bytes")
        logger.info(f"   Scrape Time: {spell['scrape_time']}s")
    
    logger.info("\n" + "=" * 80)
    logger.info("✅ TEST COMPLETE - Ready for price parsing!")
    logger.info("=" * 80)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
FFXI Item Scraper - Production Script
Scrapes items and outputs clean data with AH + Vendor prices side-by-side
"""

import argparse
import json
import requests
import sys
from pathlib import Path
from time import time, sleep
from typing import List, Dict, Optional
from bs4 import BeautifulSoup
from loguru import logger


def load_item_set(set_name: str) -> List[Dict]:
    """Load item set from file"""
    set_file = Path(f"data/item_sets/{set_name}.txt")
    
    if not set_file.exists():
        logger.error(f"Item set not found: {set_file}")
        return []
    
    items = []
    with open(set_file) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            
            parts = line.split(",")
            if len(parts) >= 2:
                items.append({
                    "item_id": int(parts[0]),
                    "item_name": parts[1],
                    "metadata": parts[2] if len(parts) > 2 else None
                })
    
    return items


def scrape_item_page(item_id: int, server: str) -> Optional[str]:
    """Scrape item page HTML"""
    url = f"https://www.ffxiah.com/item/{item_id}/{server}"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code == 200:
            return response.text
        return None
    except Exception as e:
        logger.error(f"Failed to scrape {item_id}: {e}")
        return None


def parse_ah_data(html: str) -> Optional[Dict]:
    """Parse auction house data from HTML"""
    try:
        soup = BeautifulSoup(html, 'html.parser')
        
        # Extract median price (most reliable metric)
        median_price = None
        price_divs = soup.find_all('div', class_='price')
        for div in price_divs:
            text = div.get_text()
            if 'Median' in text:
                # Extract number from text like "Median: 5,000"
                price_text = text.split(':')[-1].strip().replace(',', '')
                try:
                    median_price = int(price_text)
                except ValueError:
                    pass
        
        # Extract current stock
        stock = None
        stock_div = soup.find('div', class_='stock')
        if stock_div:
            stock_text = stock_div.get_text().replace(',', '')
            try:
                stock = int(''.join(filter(str.isdigit, stock_text)))
            except ValueError:
                pass
        
        # Extract sales velocity
        velocity = None
        velocity_div = soup.find('div', class_='velocity')
        if velocity_div:
            velocity_text = velocity_div.get_text()
            try:
                velocity = float(''.join(c for c in velocity_text if c.isdigit() or c == '.'))
            except ValueError:
                pass
        
        if median_price is not None:
            return {
                "median_price": median_price,
                "stock": stock,
                "velocity": velocity
            }
        
        return None
        
    except Exception as e:
        logger.debug(f"Parse error: {e}")
        return None


def get_vendor_data(item_id: int) -> Optional[Dict]:
    """
    Get vendor data from BG Wiki or database
    For now, returns hardcoded data for demo spells
    TODO: Implement wiki scraping or database lookup
    """
    
    # Hardcoded vendor data for common WHM spells (for demo)
    vendor_prices = {
        4607: {"npc": "Regine", "zone": "N. San d'Oria", "price": 120},       # Cure
        4608: {"npc": "Regine", "zone": "N. San d'Oria", "price": 1440},      # Cure II
        4609: {"npc": "Regine", "zone": "N. San d'Oria", "price": 3600},      # Cure III
        4610: {"npc": "Regine", "zone": "N. San d'Oria", "price": 10800},     # Cure IV
        4613: {"npc": "Regine", "zone": "N. San d'Oria", "price": 180},       # Protect
        # Add more as needed
    }
    
    return vendor_prices.get(item_id)


def scrape_and_analyze(item: Dict, server: str) -> Optional[Dict]:
    """Scrape item and return analyzed data with AH + Vendor prices"""
    
    logger.info(f"  Scraping: {item['item_name']}")
    
    # Scrape AH data
    html = scrape_item_page(item['item_id'], server)
    if not html:
        return None
    
    ah_data = parse_ah_data(html)
    vendor_data = get_vendor_data(item['item_id'])
    
    # Build result with prices side-by-side
    result = {
        "item_id": item['item_id'],
        "item_name": item['item_name'],
        "level": item.get('metadata'),
        "server": server,
        
        # Auction House Data
        "ah_median_price": ah_data['median_price'] if ah_data else None,
        "ah_stock": ah_data['stock'] if ah_data else None,
        "ah_velocity": ah_data['velocity'] if ah_data else None,
        
        # Vendor Data
        "vendor_price": vendor_data['price'] if vendor_data else None,
        "vendor_npc": vendor_data['npc'] if vendor_data else None,
        "vendor_zone": vendor_data['zone'] if vendor_data else None,
        
        # Analysis
        "best_source": None,
        "savings_gil": None,
        "savings_percent": None
    }
    
    # Determine best source
    ah_price = result['ah_median_price']
    vendor_price = result['vendor_price']
    
    if vendor_price and ah_price:
        if vendor_price < ah_price:
            result['best_source'] = 'vendor'
            result['savings_gil'] = ah_price - vendor_price
            result['savings_percent'] = round((result['savings_gil'] / ah_price) * 100, 1)
        else:
            result['best_source'] = 'ah'
    elif vendor_price:
        result['best_source'] = 'vendor'
    elif ah_price:
        result['best_source'] = 'ah'
    
    return result


def main():
    parser = argparse.ArgumentParser(description='Scrape FFXI items and analyze prices')
    parser.add_argument('item_set', help='Item set name (e.g., whm_spells)')
    parser.add_argument('--server', default='Bahamut', help='Server name (default: Bahamut)')
    parser.add_argument('--limit', type=int, help='Limit number of items to scrape')
    parser.add_argument('--output', help='Output file (default: data/processed/{set}_{server}.json)')
    
    args = parser.parse_args()
    
    logger.info("=" * 80)
    logger.info(f"FFXI ITEM SCRAPER - {args.item_set.upper()}")
    logger.info("=" * 80)
    logger.info(f"Server: {args.server}")
    
    # Load items
    items = load_item_set(args.item_set)
    if not items:
        logger.error("No items loaded!")
        return
    
    if args.limit:
        items = items[:args.limit]
    
    logger.info(f"Items: {len(items)}")
    logger.info("")
    
    # Scrape items
    results = []
    successful = 0
    failed = 0
    start_time = time()
    
    for idx, item in enumerate(items, 1):
        logger.info(f"[{idx}/{len(items)}] {item['item_name']}")
        
        result = scrape_and_analyze(item, args.server)
        
        if result:
            results.append(result)
            successful += 1
            
            # Show prices
            ah_price = result['ah_median_price']
            vendor_price = result['vendor_price']
            
            if ah_price and vendor_price:
                logger.success(f"    AH: {ah_price:>8,} gil | Vendor: {vendor_price:>8,} gil | Save: {result['savings_gil']:>8,} gil ({result['savings_percent']}%)")
            elif ah_price:
                logger.info(f"    AH: {ah_price:>8,} gil | Vendor: N/A")
            elif vendor_price:
                logger.info(f"    AH: N/A | Vendor: {vendor_price:>8,} gil")
        else:
            failed += 1
            logger.warning(f"    Failed to scrape")
        
        # Rate limiting
        if idx < len(items):
            sleep(1)
    
    duration = time() - start_time
    
    # Summary
    logger.info("\n" + "=" * 80)
    logger.info("SUMMARY")
    logger.info("=" * 80)
    logger.info(f"Scraped: {successful}/{len(items)} items in {duration/60:.2f} minutes")
    logger.info(f"Average: {duration/successful:.2f}s per item")
    
    # Calculate total savings
    total_ah_cost = sum(r['ah_median_price'] for r in results if r['ah_median_price'])
    total_best_cost = sum(
        r['vendor_price'] if r['best_source'] == 'vendor' and r['vendor_price']
        else r['ah_median_price'] if r['ah_median_price']
        else 0
        for r in results
    )
    total_savings = total_ah_cost - total_best_cost
    savings_pct = (total_savings / total_ah_cost * 100) if total_ah_cost > 0 else 0
    
    logger.info(f"\nTotal if buying all from AH: {total_ah_cost:,} gil")
    logger.info(f"Total using best sources: {total_best_cost:,} gil")
    logger.info(f"Total savings: {total_savings:,} gil ({savings_pct:.1f}%)")
    
    # Save results
    output_file = args.output or Path(f"data/processed/{args.item_set}_{args.server.lower()}.json")
    output_file = Path(output_file)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    output_data = {
        "item_set": args.item_set,
        "server": args.server,
        "scraped_at": "2025-12-30",
        "total_items": len(items),
        "successful": successful,
        "failed": failed,
        "duration_minutes": round(duration / 60, 2),
        "total_ah_cost": total_ah_cost,
        "total_best_cost": total_best_cost,
        "total_savings": total_savings,
        "savings_percent": round(savings_pct, 1),
        "items": results
    }
    
    with open(output_file, 'w') as f:
        json.dump(output_data, f, indent=2)
    
    logger.success(f"\n✅ Results saved to: {output_file}")
    logger.info(f"   File size: {output_file.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()

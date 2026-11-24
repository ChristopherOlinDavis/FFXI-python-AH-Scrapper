#!/usr/bin/env python3
"""
Multi-Server Scraper
Scrapes ALL servers for a given item set in parallel
"""

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from time import sleep, time

from loguru import logger

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

# FFXI Servers
SERVERS = [
    "Asura", "Bahamut", "Carbuncle", "Cerberus", "Fenrir",
    "Lakshmi", "Leviathan", "Odin", "Phoenix", "Quetzalcoatl",
    "Ragnarok", "Shiva", "Siren", "Valefor", "Bismarck", "Ramuh"
]


def scrape_server_category(server_name: str, category: str, item_list: list) -> dict:
    """
    Scrape a category for one server

    Args:
        server_name: Server name (e.g., "Asura")
        category: Category name (e.g., "white_magic")
        item_list: List of item dicts

    Returns:
        Results dict with timing and status
    """
    start_time = time()

    logger.info(f"[{server_name}] Starting {category} scrape ({len(item_list)} items)")

    try:
        from ffxi_ah_scraper.analyzers.cost_analyzer import CostAnalyzer
        from ffxi_ah_scraper.database.connection import get_session

        session = get_session()
        analyzer = CostAnalyzer(session)

        results = []
        succeeded = 0
        failed = 0

        for idx, item in enumerate(item_list, 1):
            try:
                # Scrape and analyze
                costs = analyzer.analyze_all_costs(item['item_id'], server_name)

                if costs:
                    result = {
                        "item_id": item['item_id'],
                        "item_name": item['item_name'],
                        "server": server_name,
                        "timestamp": datetime.utcnow().isoformat(),
                        "acquisition": costs
                    }
                    results.append(result)
                    succeeded += 1

                    if idx % 10 == 0:
                        logger.info(f"[{server_name}] Progress: {idx}/{len(item_list)}")

                # Rate limiting
                sleep(0.5)

            except Exception as e:
                logger.error(f"[{server_name}] Failed {item['item_name']}: {e}")
                failed += 1

        session.close()

        duration = time() - start_time

        return {
            "server": server_name,
            "category": category,
            "total_items": len(item_list),
            "succeeded": succeeded,
            "failed": failed,
            "duration_seconds": round(duration, 2),
            "results": results
        }

    except Exception as e:
        logger.error(f"[{server_name}] Fatal error: {e}")
        return {
            "server": server_name,
            "category": category,
            "error": str(e),
            "succeeded": 0,
            "failed": len(item_list)
        }


def load_item_set(set_name: str) -> list:
    """Load item set from file"""
    set_file = Path(__file__).parent.parent / "data" / "item_sets" / f"{set_name}.txt"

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


def scrape_all_servers(category: str, servers: list, max_workers: int = 4):
    """
    Scrape category across all servers in parallel

    Args:
        category: Item set name (e.g., "whm_spells")
        servers: List of server names
        max_workers: Max concurrent scrapers
    """
    logger.info("=" * 80)
    logger.info(f"MULTI-SERVER SCRAPER: {category}")
    logger.info("=" * 80)
    logger.info(f"Servers: {len(servers)}")
    logger.info(f"Workers: {max_workers}")

    # Load item list
    items = load_item_set(category)
    if not items:
        logger.error("No items to scrape")
        return

    logger.info(f"Items: {len(items)}")
    logger.info("")

    # Scrape in parallel
    start_time = time()
    all_results = []

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Submit all tasks
        futures = {
            executor.submit(scrape_server_category, server, category, items): server
            for server in servers
        }

        # Collect results as they complete
        for future in as_completed(futures):
            server = futures[future]
            try:
                result = future.result()
                all_results.append(result)

                logger.success(
                    f"✓ {server:15s}: {result['succeeded']}/{result['total_items']} items "
                    f"in {result['duration_seconds']}s"
                )

            except Exception as e:
                logger.error(f"✗ {server}: {e}")

    total_duration = time() - start_time

    # Summary
    logger.info("")
    logger.info("=" * 80)
    logger.info("SUMMARY")
    logger.info("=" * 80)

    total_succeeded = sum(r['succeeded'] for r in all_results)
    total_failed = sum(r['failed'] for r in all_results)
    total_items = total_succeeded + total_failed

    logger.info(f"Total items scraped: {total_succeeded:,}/{total_items:,}")
    logger.info(f"Success rate: {total_succeeded/total_items*100:.1f}%")
    logger.info(f"Total duration: {total_duration:.1f}s")
    logger.info(f"Items per second: {total_succeeded/total_duration:.2f}")

    # Save combined results
    output_file = Path(f"data/processed/{category}_all_servers.json")
    output_file.parent.mkdir(parents=True, exist_ok=True)

    with open(output_file, 'w') as f:
        json.dump({
            "category": category,
            "scraped_at": datetime.utcnow().isoformat(),
            "total_servers": len(servers),
            "total_items": total_items,
            "success_rate": f"{total_succeeded/total_items*100:.1f}%",
            "duration_seconds": round(total_duration, 2),
            "servers": all_results
        }, f, indent=2)

    logger.success(f"\n✅ Saved to: {output_file}")
    logger.info(f"   {total_succeeded:,} item-server combinations")

    # Save per-server files
    for result in all_results:
        if result['succeeded'] > 0:
            server_file = Path(f"data/processed/{category}_{result['server'].lower()}.json")
            with open(server_file, 'w') as f:
                json.dump(result['results'], f, indent=2)

            logger.info(f"   Saved {result['server']}: {server_file}")


def main():
    parser = argparse.ArgumentParser(
        description="Scrape item sets across all FFXI servers"
    )
    parser.add_argument(
        "category",
        help="Item set name (e.g., whm_spells)"
    )
    parser.add_argument(
        "--servers",
        nargs="+",
        default=SERVERS,
        help="List of servers (default: all servers)"
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=4,
        help="Max concurrent workers (default: 4)"
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Test mode - only scrape 2 servers"
    )

    args = parser.parse_args()

    servers = args.servers
    if args.test:
        servers = servers[:2]  # Only first 2 servers for testing
        logger.warning("TEST MODE: Only scraping first 2 servers")

    scrape_all_servers(args.category, servers, args.workers)


if __name__ == "__main__":
    main()

"""Batch scraper for processing multiple items efficiently"""

import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from loguru import logger

from ..parsers.item_parser import ItemParser
from ..parsers.wiki_parser import WikiParser
from ..scrapers.playwright_scraper import PlaywrightScraper


@dataclass
class BatchConfig:
    """Configuration for batch scraping"""

    # Scraping settings
    delay_between_items: float = 3.0  # Seconds between items
    delay_between_sources: float = 2.0  # Seconds between different sources
    max_retries: int = 3
    timeout: int = 30000

    # Sources to scrape
    scrape_ffxiah: bool = True
    scrape_bg_wiki: bool = True
    scrape_ffxiclopedia: bool = False  # Disabled by default due to bot protection

    # Output settings
    save_html: bool = True
    save_json: bool = True
    output_dir: Optional[Path] = None

    # Error handling
    stop_on_error: bool = False
    skip_existing: bool = True


@dataclass
class ScrapeResult:
    """Result of scraping a single item"""

    item_id: int
    item_name: str
    success: bool
    sources_scraped: List[str]
    sources_failed: List[str]
    error_message: Optional[str] = None
    data: Optional[Dict[str, Any]] = None


class BatchScraper:
    """Scrape multiple items in batch"""

    def __init__(self, config: Optional[BatchConfig] = None):
        """
        Initialize batch scraper

        Args:
            config: Batch configuration
        """
        self.config = config or BatchConfig()
        self.results: List[ScrapeResult] = []

        # Setup output directory
        if self.config.output_dir is None:
            self.config.output_dir = Path("data")

        self.config.output_dir.mkdir(parents=True, exist_ok=True)
        (self.config.output_dir / "raw").mkdir(exist_ok=True)
        (self.config.output_dir / "processed").mkdir(exist_ok=True)

    def scrape_items(self, item_list: List[Dict[str, Any]]) -> List[ScrapeResult]:
        """
        Scrape a list of items

        Args:
            item_list: List of dicts with 'item_id' and 'name' keys

        Returns:
            List of ScrapeResult objects
        """
        logger.info(f"Starting batch scrape of {len(item_list)} items")
        self.results = []

        for idx, item_info in enumerate(item_list, 1):
            logger.info(f"\n{'='*70}")
            logger.info(f"Processing item {idx}/{len(item_list)}: {item_info['name']}")
            logger.info(f"{'='*70}")

            result = self._scrape_single_item(item_info)
            self.results.append(result)

            if not result.success and self.config.stop_on_error:
                logger.error("Stopping batch due to error")
                break

            # Delay between items
            if idx < len(item_list):
                logger.debug(f"Waiting {self.config.delay_between_items}s before next item...")
                time.sleep(self.config.delay_between_items)

        self._print_summary()
        return self.results

    def scrape_from_file(self, file_path: Path) -> List[ScrapeResult]:
        """
        Scrape items from a file

        File format (one per line):
            item_id,item_name
            5477,Warrior Die
            1234,Some Item

        Args:
            file_path: Path to item list file

        Returns:
            List of ScrapeResult objects
        """
        logger.info(f"Loading items from {file_path}")

        items = []
        with open(file_path, "r") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue

                parts = line.split(",", 1)
                if len(parts) == 2:
                    item_id = int(parts[0].strip())
                    item_name = parts[1].strip()
                    items.append({"item_id": item_id, "name": item_name})

        logger.info(f"Loaded {len(items)} items")
        return self.scrape_items(items)

    def _scrape_single_item(self, item_info: Dict[str, Any]) -> ScrapeResult:
        """Scrape a single item from all enabled sources"""
        item_id = item_info["item_id"]
        item_name = item_info["name"]

        sources_scraped = []
        sources_failed = []
        item_data = {}

        try:
            # Check if already scraped
            if self.config.skip_existing:
                output_file = self._get_output_path(item_id, item_name, "ffxiah", "json")
                if output_file.exists():
                    logger.info(f"Skipping {item_name} - already scraped")
                    return ScrapeResult(
                        item_id=item_id,
                        item_name=item_name,
                        success=True,
                        sources_scraped=["cached"],
                        sources_failed=[],
                    )

            # Scrape FFXIAH
            if self.config.scrape_ffxiah:
                ffxiah_data = self._scrape_ffxiah(item_id, item_name)
                if ffxiah_data:
                    sources_scraped.append("ffxiah")
                    item_data["ffxiah"] = ffxiah_data
                else:
                    sources_failed.append("ffxiah")

                time.sleep(self.config.delay_between_sources)

            # Scrape BG Wiki
            if self.config.scrape_bg_wiki and "ffxiah" in item_data:
                # Get wiki URL from ffxiah data
                wiki_url = item_data["ffxiah"].get("external_links", {}).get("bg_wiki")

                if wiki_url:
                    wiki_data = self._scrape_wiki(wiki_url, "bg_wiki", item_id, item_name)
                    if wiki_data:
                        sources_scraped.append("bg_wiki")
                        item_data["bg_wiki"] = wiki_data
                    else:
                        sources_failed.append("bg_wiki")

                    time.sleep(self.config.delay_between_sources)

            # Scrape FFXIclopedia (if enabled)
            if self.config.scrape_ffxiclopedia and "ffxiah" in item_data:
                wiki_url = item_data["ffxiah"].get("external_links", {}).get("ffxiclopedia")

                if wiki_url:
                    wiki_data = self._scrape_wiki(
                        wiki_url, "ffxiclopedia", item_id, item_name
                    )
                    if wiki_data:
                        sources_scraped.append("ffxiclopedia")
                        item_data["ffxiclopedia"] = wiki_data
                    else:
                        sources_failed.append("ffxiclopedia")

            # Determine success
            success = len(sources_scraped) > 0

            return ScrapeResult(
                item_id=item_id,
                item_name=item_name,
                success=success,
                sources_scraped=sources_scraped,
                sources_failed=sources_failed,
                data=item_data if success else None,
            )

        except Exception as e:
            logger.error(f"Error scraping {item_name}: {str(e)}")
            return ScrapeResult(
                item_id=item_id,
                item_name=item_name,
                success=False,
                sources_scraped=sources_scraped,
                sources_failed=sources_failed,
                error_message=str(e),
            )

    def _scrape_ffxiah(self, item_id: int, item_name: str) -> Optional[Dict[str, Any]]:
        """Scrape FFXIAH for an item"""
        url = f"https://www.ffxiah.com/item/{item_id}/{item_name.lower().replace(' ', '-')}"

        logger.info(f"Scraping FFXIAH: {url}")

        scraper_config = {
            "headless": True,
            "timeout": self.config.timeout,
        }

        scraper = PlaywrightScraper(scraper_config)

        try:
            scraper.setup()
            html = scraper.scrape_with_retry(url, max_retries=self.config.max_retries)

            if not html:
                logger.warning("Failed to fetch FFXIAH page")
                return None

            # Save HTML
            if self.config.save_html:
                html_path = self._get_output_path(item_id, item_name, "ffxiah", "html")
                html_path.write_text(html)
                logger.debug(f"Saved HTML: {html_path}")

            # Parse data
            parser = ItemParser(html)
            data = parser.extract_item_data()

            # Save JSON
            if self.config.save_json:
                import json

                json_path = self._get_output_path(item_id, item_name, "ffxiah", "json")
                with open(json_path, "w") as f:
                    json.dump(data, f, indent=2, default=str)
                logger.debug(f"Saved JSON: {json_path}")

            logger.success(f"✓ FFXIAH scraped successfully")
            return data

        except Exception as e:
            logger.error(f"Error scraping FFXIAH: {str(e)}")
            return None
        finally:
            scraper.teardown()

    def _scrape_wiki(
        self, url: str, wiki_type: str, item_id: int, item_name: str
    ) -> Optional[Dict[str, Any]]:
        """Scrape a wiki for an item"""
        logger.info(f"Scraping {wiki_type}: {url}")

        scraper_config = {
            "headless": True,
            "timeout": self.config.timeout,
        }

        scraper = PlaywrightScraper(scraper_config)

        try:
            scraper.setup()
            html = scraper.scrape_with_retry(url, max_retries=self.config.max_retries)

            if not html:
                logger.warning(f"Failed to fetch {wiki_type} page")
                return None

            # Save HTML
            if self.config.save_html:
                html_path = self._get_output_path(item_id, item_name, wiki_type, "html")
                html_path.write_text(html)
                logger.debug(f"Saved HTML: {html_path}")

            # Parse data
            parser = WikiParser(html, wiki_type=wiki_type)
            data = parser.extract_acquisition_data()

            # Save JSON
            if self.config.save_json:
                import json

                json_path = self._get_output_path(item_id, item_name, wiki_type, "json")
                with open(json_path, "w") as f:
                    json.dump(data, f, indent=2, default=str)
                logger.debug(f"Saved JSON: {json_path}")

            logger.success(f"✓ {wiki_type} scraped successfully")
            return data

        except Exception as e:
            logger.error(f"Error scraping {wiki_type}: {str(e)}")
            return None
        finally:
            scraper.teardown()

    def _get_output_path(
        self, item_id: int, item_name: str, source: str, ext: str
    ) -> Path:
        """Get output file path"""
        # Sanitize item name for filename
        safe_name = item_name.lower().replace(" ", "_").replace("'", "")
        filename = f"{safe_name}_{item_id}_{source}.{ext}"

        if ext == "html":
            return self.config.output_dir / "raw" / filename
        else:
            return self.config.output_dir / "processed" / filename

    def _print_summary(self):
        """Print batch scraping summary"""
        logger.info("\n" + "=" * 70)
        logger.info("BATCH SCRAPE SUMMARY")
        logger.info("=" * 70)

        total = len(self.results)
        successful = sum(1 for r in self.results if r.success)
        failed = total - successful

        logger.info(f"Total items: {total}")
        logger.success(f"Successful: {successful}")
        if failed > 0:
            logger.error(f"Failed: {failed}")

        # Source statistics
        source_stats = {}
        for result in self.results:
            for source in result.sources_scraped:
                source_stats[source] = source_stats.get(source, 0) + 1

        if source_stats:
            logger.info("\nSources scraped:")
            for source, count in sorted(source_stats.items()):
                logger.info(f"  {source}: {count}")

        # Failed items
        failed_items = [r for r in self.results if not r.success]
        if failed_items:
            logger.info("\nFailed items:")
            for result in failed_items:
                logger.error(f"  {result.item_name} (ID: {result.item_id})")
                if result.error_message:
                    logger.error(f"    Error: {result.error_message}")

        logger.info("=" * 70)

    def get_success_rate(self) -> float:
        """Calculate success rate"""
        if not self.results:
            return 0.0

        successful = sum(1 for r in self.results if r.success)
        return (successful / len(self.results)) * 100

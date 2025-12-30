"""Base scraper class defining the interface for all scrapers"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
from pathlib import Path
import time
from loguru import logger


class BaseScraper(ABC):
    """Abstract base class for FFXI AH scrapers"""

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the scraper with configuration

        Args:
            config: Configuration dictionary containing scraper settings
        """
        self.config = config
        self.headless = config.get("scraper", {}).get("headless", True)
        self.timeout = config.get("scraper", {}).get("timeout", 30000)
        self.request_delay = config.get("scraper", {}).get("request_delay", 2)
        self.max_retries = config.get("scraper", {}).get("max_retries", 3)
        self.user_agent = config.get("scraper", {}).get("user_agent", "")
        self.base_url = config.get("urls", {}).get("base_url", "")

        logger.info(f"Initialized {self.__class__.__name__}")

    @abstractmethod
    def setup(self) -> None:
        """Set up the browser/driver"""
        pass

    @abstractmethod
    def teardown(self) -> None:
        """Clean up resources"""
        pass

    @abstractmethod
    def navigate_to(self, url: str) -> bool:
        """
        Navigate to a URL

        Args:
            url: The URL to navigate to

        Returns:
            bool: True if navigation was successful, False otherwise
        """
        pass

    @abstractmethod
    def get_page_source(self) -> str:
        """
        Get the current page's HTML source

        Returns:
            str: The HTML source code
        """
        pass

    @abstractmethod
    def wait_for_element(self, selector: str, timeout: Optional[int] = None) -> bool:
        """
        Wait for an element to be present

        Args:
            selector: CSS selector for the element
            timeout: Optional timeout in milliseconds

        Returns:
            bool: True if element was found, False otherwise
        """
        pass

    def scrape_with_retry(self, url: str) -> Optional[str]:
        """
        Scrape a URL with retry logic

        Args:
            url: The URL to scrape

        Returns:
            Optional[str]: The HTML content if successful, None otherwise
        """
        for attempt in range(self.max_retries):
            try:
                logger.info(f"Scraping {url} (attempt {attempt + 1}/{self.max_retries})")

                if self.navigate_to(url):
                    time.sleep(self.request_delay)
                    html = self.get_page_source()
                    logger.success(f"Successfully scraped {url}")
                    return html
                else:
                    logger.warning(f"Failed to navigate to {url}")

            except Exception as e:
                logger.error(f"Error scraping {url}: {str(e)}")

            if attempt < self.max_retries - 1:
                wait_time = 2 ** attempt
                logger.info(f"Waiting {wait_time}s before retry...")
                time.sleep(wait_time)

        logger.error(f"Failed to scrape {url} after {self.max_retries} attempts")
        return None

    def save_html(self, html: str, filename: str, output_dir: str = "data/raw") -> None:
        """
        Save HTML content to a file

        Args:
            html: The HTML content to save
            filename: Name of the file
            output_dir: Directory to save the file in
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        file_path = output_path / filename
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(html)

        logger.info(f"Saved HTML to {file_path}")

    def __enter__(self):
        """Context manager entry"""
        self.setup()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.teardown()

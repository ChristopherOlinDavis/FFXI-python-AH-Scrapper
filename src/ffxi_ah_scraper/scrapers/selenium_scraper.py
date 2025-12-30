"""Selenium-based scraper implementation"""

from typing import Dict, Any, Optional
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import TimeoutException, WebDriverException
from loguru import logger

from .base_scraper import BaseScraper


class SeleniumScraper(BaseScraper):
    """Scraper implementation using Selenium"""

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize Selenium scraper

        Args:
            config: Configuration dictionary
        """
        super().__init__(config)
        self.driver = None

    def setup(self) -> None:
        """Set up Selenium WebDriver"""
        try:
            logger.info("Setting up Selenium WebDriver")

            # Configure Chrome options
            chrome_options = ChromeOptions()

            if self.headless:
                chrome_options.add_argument("--headless")

            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-gpu")

            if self.user_agent:
                chrome_options.add_argument(f"user-agent={self.user_agent}")

            # Initialize WebDriver
            self.driver = webdriver.Chrome(options=chrome_options)
            self.driver.set_page_load_timeout(self.timeout / 1000)

            logger.success("Selenium WebDriver setup complete")

        except Exception as e:
            logger.error(f"Failed to set up Selenium: {str(e)}")
            raise

    def teardown(self) -> None:
        """Clean up Selenium resources"""
        try:
            logger.info("Tearing down Selenium WebDriver")

            if self.driver:
                self.driver.quit()

            logger.success("Selenium teardown complete")

        except Exception as e:
            logger.error(f"Error during Selenium teardown: {str(e)}")

    def navigate_to(self, url: str) -> bool:
        """
        Navigate to a URL using Selenium

        Args:
            url: The URL to navigate to

        Returns:
            bool: True if navigation was successful, False otherwise
        """
        try:
            if not self.driver:
                logger.error("WebDriver not initialized")
                return False

            logger.debug(f"Navigating to {url}")
            self.driver.get(url)
            logger.debug(f"Successfully navigated to {url}")
            return True

        except TimeoutException:
            logger.error(f"Timeout while navigating to {url}")
            return False
        except WebDriverException as e:
            logger.error(f"WebDriver error navigating to {url}: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"Error navigating to {url}: {str(e)}")
            return False

    def get_page_source(self) -> str:
        """
        Get the current page's HTML source

        Returns:
            str: The HTML source code
        """
        if not self.driver:
            logger.error("WebDriver not initialized")
            return ""

        try:
            return self.driver.page_source
        except Exception as e:
            logger.error(f"Error getting page source: {str(e)}")
            return ""

    def wait_for_element(self, selector: str, timeout: Optional[int] = None) -> bool:
        """
        Wait for an element to be present (using CSS selector)

        Args:
            selector: CSS selector for the element
            timeout: Optional timeout in milliseconds

        Returns:
            bool: True if element was found, False otherwise
        """
        if not self.driver:
            logger.error("WebDriver not initialized")
            return False

        try:
            wait_timeout = (timeout if timeout else self.timeout) / 1000
            WebDriverWait(self.driver, wait_timeout).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, selector))
            )
            logger.debug(f"Element found: {selector}")
            return True

        except TimeoutException:
            logger.warning(f"Timeout waiting for element: {selector}")
            return False
        except Exception as e:
            logger.error(f"Error waiting for element {selector}: {str(e)}")
            return False

    def click_element(self, selector: str) -> bool:
        """
        Click an element on the page

        Args:
            selector: CSS selector for the element

        Returns:
            bool: True if click was successful, False otherwise
        """
        if not self.driver:
            logger.error("WebDriver not initialized")
            return False

        try:
            element = self.driver.find_element(By.CSS_SELECTOR, selector)
            element.click()
            logger.debug(f"Clicked element: {selector}")
            return True

        except Exception as e:
            logger.error(f"Error clicking element {selector}: {str(e)}")
            return False

    def type_text(self, selector: str, text: str) -> bool:
        """
        Type text into an input field

        Args:
            selector: CSS selector for the input field
            text: Text to type

        Returns:
            bool: True if typing was successful, False otherwise
        """
        if not self.driver:
            logger.error("WebDriver not initialized")
            return False

        try:
            element = self.driver.find_element(By.CSS_SELECTOR, selector)
            element.clear()
            element.send_keys(text)
            logger.debug(f"Typed text into {selector}")
            return True

        except Exception as e:
            logger.error(f"Error typing into {selector}: {str(e)}")
            return False

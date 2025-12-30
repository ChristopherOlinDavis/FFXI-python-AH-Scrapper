"""Playwright-based scraper implementation"""

from typing import Dict, Any, Optional
from playwright.sync_api import sync_playwright, Browser, Page, TimeoutError as PlaywrightTimeoutError
from loguru import logger

from .base_scraper import BaseScraper


class PlaywrightScraper(BaseScraper):
    """Scraper implementation using Playwright"""

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize Playwright scraper

        Args:
            config: Configuration dictionary
        """
        super().__init__(config)
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None

    def setup(self) -> None:
        """Set up Playwright browser"""
        try:
            logger.info("Setting up Playwright browser")
            self.playwright = sync_playwright().start()

            # Launch browser (Chromium by default)
            # Use non-headless mode for sites with bot detection (like Fandom)
            self.browser = self.playwright.chromium.launch(
                headless=self.headless,
                args=[
                    '--no-sandbox',
                    '--disable-setuid-sandbox',
                    '--disable-blink-features=AutomationControlled'  # Hide automation
                ]
            )

            # Create browser context with realistic settings
            context_options = {
                'viewport': {'width': 1920, 'height': 1080},
                'locale': 'en-US',
            }
            if self.user_agent:
                context_options['user_agent'] = self.user_agent
            else:
                # Use a realistic user agent if none provided
                context_options['user_agent'] = (
                    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 '
                    '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                )

            context = self.browser.new_context(**context_options)

            # Hide webdriver property
            context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
            """)

            # Create new page
            self.page = context.new_page()
            self.page.set_default_timeout(self.timeout)

            logger.success("Playwright browser setup complete")

        except Exception as e:
            logger.error(f"Failed to set up Playwright: {str(e)}")
            raise

    def teardown(self) -> None:
        """Clean up Playwright resources"""
        try:
            logger.info("Tearing down Playwright browser")

            if self.page:
                self.page.close()

            if self.browser:
                self.browser.close()

            if self.playwright:
                self.playwright.stop()

            logger.success("Playwright teardown complete")

        except Exception as e:
            logger.error(f"Error during Playwright teardown: {str(e)}")

    def navigate_to(self, url: str) -> bool:
        """
        Navigate to a URL using Playwright

        Args:
            url: The URL to navigate to

        Returns:
            bool: True if navigation was successful, False otherwise
        """
        try:
            if not self.page:
                logger.error("Page not initialized")
                return False

            logger.debug(f"Navigating to {url}")

            # Use networkidle for better page load detection (helps with JS-heavy sites)
            wait_until = "networkidle" if "fandom.com" in url else "domcontentloaded"
            response = self.page.goto(url, wait_until=wait_until)

            if response and response.ok:
                # For Fandom sites (FFXIclopedia), wait a bit longer for JS to finish
                if "fandom.com" in url:
                    logger.debug("Detected Fandom site, waiting for content to load...")
                    try:
                        # Wait for main content area to be present
                        self.page.wait_for_selector(".mw-parser-output", timeout=10000)
                    except:
                        pass  # Continue even if selector not found

                logger.debug(f"Successfully navigated to {url}")
                return True
            else:
                logger.warning(f"Navigation to {url} returned status: {response.status if response else 'None'}")
                return False

        except PlaywrightTimeoutError:
            logger.error(f"Timeout while navigating to {url}")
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
        if not self.page:
            logger.error("Page not initialized")
            return ""

        try:
            return self.page.content()
        except Exception as e:
            logger.error(f"Error getting page source: {str(e)}")
            return ""

    def wait_for_element(self, selector: str, timeout: Optional[int] = None) -> bool:
        """
        Wait for an element to be present

        Args:
            selector: CSS selector for the element
            timeout: Optional timeout in milliseconds

        Returns:
            bool: True if element was found, False otherwise
        """
        if not self.page:
            logger.error("Page not initialized")
            return False

        try:
            wait_timeout = timeout if timeout else self.timeout
            self.page.wait_for_selector(selector, timeout=wait_timeout)
            logger.debug(f"Element found: {selector}")
            return True

        except PlaywrightTimeoutError:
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
        if not self.page:
            logger.error("Page not initialized")
            return False

        try:
            self.page.click(selector)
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
        if not self.page:
            logger.error("Page not initialized")
            return False

        try:
            self.page.fill(selector, text)
            logger.debug(f"Typed text into {selector}")
            return True

        except Exception as e:
            logger.error(f"Error typing into {selector}: {str(e)}")
            return False

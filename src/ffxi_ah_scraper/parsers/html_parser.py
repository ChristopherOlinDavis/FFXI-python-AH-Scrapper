"""HTML parser for extracting data from FFXI AH pages"""

from typing import Dict, List, Optional, Any
from bs4 import BeautifulSoup
from loguru import logger


class HTMLParser:
    """Generic HTML parser using BeautifulSoup"""

    def __init__(self, html: str, parser: str = "lxml"):
        """
        Initialize the HTML parser

        Args:
            html: HTML content to parse
            parser: Parser to use (lxml, html.parser, etc.)
        """
        self.html = html
        self.parser = parser
        self.soup: Optional[BeautifulSoup] = None
        self._parse()

    def _parse(self) -> None:
        """Parse the HTML content"""
        try:
            self.soup = BeautifulSoup(self.html, self.parser)
            logger.debug("HTML parsed successfully")
        except Exception as e:
            logger.error(f"Error parsing HTML: {str(e)}")
            raise

    def find_element(self, selector: str) -> Optional[Any]:
        """
        Find a single element using CSS selector

        Args:
            selector: CSS selector

        Returns:
            The first matching element or None
        """
        if not self.soup:
            logger.error("Soup not initialized")
            return None

        try:
            return self.soup.select_one(selector)
        except Exception as e:
            logger.error(f"Error finding element with selector '{selector}': {str(e)}")
            return None

    def find_elements(self, selector: str) -> List[Any]:
        """
        Find all elements matching the CSS selector

        Args:
            selector: CSS selector

        Returns:
            List of matching elements
        """
        if not self.soup:
            logger.error("Soup not initialized")
            return []

        try:
            return self.soup.select(selector)
        except Exception as e:
            logger.error(f"Error finding elements with selector '{selector}': {str(e)}")
            return []

    def get_text(self, selector: str, default: str = "") -> str:
        """
        Get text content of an element

        Args:
            selector: CSS selector
            default: Default value if element not found

        Returns:
            Text content or default value
        """
        element = self.find_element(selector)
        if element:
            return element.get_text(strip=True)
        return default

    def get_attribute(self, selector: str, attribute: str, default: str = "") -> str:
        """
        Get attribute value of an element

        Args:
            selector: CSS selector
            attribute: Attribute name
            default: Default value if element/attribute not found

        Returns:
            Attribute value or default value
        """
        element = self.find_element(selector)
        if element and element.has_attr(attribute):
            return element[attribute]
        return default

    def extract_table_data(self, table_selector: str) -> List[Dict[str, str]]:
        """
        Extract data from an HTML table

        Args:
            table_selector: CSS selector for the table

        Returns:
            List of dictionaries representing table rows
        """
        table = self.find_element(table_selector)
        if not table:
            logger.warning(f"Table not found with selector: {table_selector}")
            return []

        try:
            headers = [th.get_text(strip=True) for th in table.select("thead th")]
            if not headers:
                headers = [th.get_text(strip=True) for th in table.select("tr:first-child th")]

            rows = []
            for row in table.select("tbody tr"):
                cells = [td.get_text(strip=True) for td in row.select("td")]
                if cells and len(cells) == len(headers):
                    rows.append(dict(zip(headers, cells)))

            logger.debug(f"Extracted {len(rows)} rows from table")
            return rows

        except Exception as e:
            logger.error(f"Error extracting table data: {str(e)}")
            return []

    def extract_list_data(self, container_selector: str, item_selector: str) -> List[str]:
        """
        Extract text from a list of elements

        Args:
            container_selector: CSS selector for the container
            item_selector: CSS selector for list items (relative to container)

        Returns:
            List of text values
        """
        container = self.find_element(container_selector)
        if not container:
            logger.warning(f"Container not found with selector: {container_selector}")
            return []

        try:
            items = container.select(item_selector)
            return [item.get_text(strip=True) for item in items]
        except Exception as e:
            logger.error(f"Error extracting list data: {str(e)}")
            return []

    def has_element(self, selector: str) -> bool:
        """
        Check if an element exists

        Args:
            selector: CSS selector

        Returns:
            True if element exists, False otherwise
        """
        return self.find_element(selector) is not None

"""Parser for FFXI AH item pages"""

from typing import Dict, List, Optional, Any
from datetime import datetime
from loguru import logger

from .html_parser import HTMLParser


class ItemParser(HTMLParser):
    """Parser specifically for FFXI AH item data"""

    def __init__(self, html: str):
        """
        Initialize the item parser

        Args:
            html: HTML content of an item page
        """
        super().__init__(html)

    def extract_item_data(self) -> Dict[str, Any]:
        """
        Extract item data from the page

        Returns:
            Dictionary containing item information
        """
        try:
            item_data = {
                "item_id": self._extract_item_id(),
                "item_name": self._extract_item_name(),
                "category": self._extract_category(),
                "description": self._extract_description(),
                "price_data": self._extract_price_data(),
                "stock_data": self._extract_stock_data(),
                "server_data": self._extract_server_data(),
                "last_updated": datetime.now().isoformat(),
            }

            logger.debug(f"Extracted data for item: {item_data.get('item_name', 'Unknown')}")
            return item_data

        except Exception as e:
            logger.error(f"Error extracting item data: {str(e)}")
            return {}

    def _extract_item_id(self) -> str:
        """Extract item ID from the page"""
        # This is a placeholder implementation
        # Update selectors based on actual FFXI AH HTML structure
        item_id = self.get_attribute("meta[property='og:url']", "content")
        if item_id and "/" in item_id:
            return item_id.split("/")[-1]
        return ""

    def _extract_item_name(self) -> str:
        """Extract item name"""
        # Update selector based on actual HTML structure
        name = self.get_text("h1.item-name")
        if not name:
            name = self.get_text("meta[property='og:title']")
        return name

    def _extract_category(self) -> str:
        """Extract item category"""
        # Update selector based on actual HTML structure
        return self.get_text(".item-category")

    def _extract_description(self) -> str:
        """Extract item description"""
        # Update selector based on actual HTML structure
        return self.get_text(".item-description")

    def _extract_price_data(self) -> List[Dict[str, Any]]:
        """
        Extract price information

        Returns:
            List of price data dictionaries
        """
        # This is a placeholder - update based on actual HTML structure
        price_table = self.extract_table_data("table.price-table")

        prices = []
        for row in price_table:
            price_entry = {
                "server": row.get("Server", ""),
                "price": self._parse_price(row.get("Price", "0")),
                "stock": self._parse_number(row.get("Stock", "0")),
                "seller": row.get("Seller", ""),
                "timestamp": row.get("Last Updated", ""),
            }
            prices.append(price_entry)

        return prices

    def _extract_stock_data(self) -> Dict[str, int]:
        """
        Extract stock information across servers

        Returns:
            Dictionary mapping servers to stock counts
        """
        # Placeholder implementation
        stock_data = {}

        # Update selector based on actual HTML structure
        stock_elements = self.find_elements(".stock-info")

        for element in stock_elements:
            server = element.select_one(".server-name")
            stock = element.select_one(".stock-count")

            if server and stock:
                server_name = server.get_text(strip=True)
                stock_count = self._parse_number(stock.get_text(strip=True))
                stock_data[server_name] = stock_count

        return stock_data

    def _extract_server_data(self) -> List[str]:
        """
        Extract list of servers where item is available

        Returns:
            List of server names
        """
        # Update selector based on actual HTML structure
        return self.extract_list_data(".server-list", ".server-item")

    def _parse_price(self, price_str: str) -> int:
        """
        Parse price string to integer

        Args:
            price_str: Price string (e.g., "1,234 gil", "1234")

        Returns:
            Price as integer
        """
        try:
            # Remove common formatting
            clean_price = price_str.replace(",", "").replace("gil", "").strip()
            return int(clean_price)
        except (ValueError, AttributeError):
            logger.warning(f"Could not parse price: {price_str}")
            return 0

    def _parse_number(self, num_str: str) -> int:
        """
        Parse number string to integer

        Args:
            num_str: Number string (e.g., "1,234", "1234")

        Returns:
            Number as integer
        """
        try:
            clean_num = num_str.replace(",", "").strip()
            return int(clean_num)
        except (ValueError, AttributeError):
            logger.warning(f"Could not parse number: {num_str}")
            return 0

    def extract_search_results(self) -> List[Dict[str, str]]:
        """
        Extract item data from search results page

        Returns:
            List of items found in search results
        """
        try:
            # Update selector based on actual HTML structure
            items = []

            item_elements = self.find_elements(".search-result-item")

            for element in item_elements:
                item = {
                    "item_id": element.get("data-item-id", ""),
                    "item_name": element.select_one(".item-name").get_text(strip=True) if element.select_one(".item-name") else "",
                    "category": element.select_one(".category").get_text(strip=True) if element.select_one(".category") else "",
                    "url": element.select_one("a")["href"] if element.select_one("a") else "",
                }
                items.append(item)

            logger.debug(f"Extracted {len(items)} items from search results")
            return items

        except Exception as e:
            logger.error(f"Error extracting search results: {str(e)}")
            return []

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
                "vendor_prices": self._extract_vendor_prices(),
                "external_links": self._extract_external_links(),
                "last_updated": datetime.now().isoformat(),
            }

            logger.debug(f"Extracted data for item: {item_data.get('item_name', 'Unknown')}")
            return item_data

        except Exception as e:
            logger.error(f"Error extracting item data: {str(e)}")
            return {}

    def _extract_item_id(self) -> str:
        """Extract item ID from the page"""
        # Try to extract from image src (icon URL contains item ID)
        img_src = self.get_attribute("img.img_border", "src")
        if img_src and "/icon/" in img_src:
            # Extract ID from URL like: https://static.ffxiah.com/images/icon/5477.png
            return img_src.split("/icon/")[-1].replace(".png", "")
        return ""

    def _extract_item_name(self) -> str:
        """Extract item name from ffxiah.com"""
        # Item name is in: <span class="item-name"><span>Warrior Die</span></span>
        name = self.get_text(".item-name span")
        if not name:
            # Fallback to h1 tag
            name = self.get_text("h1")
        return name.strip() if name else ""

    def _extract_category(self) -> str:
        """Extract item category from breadcrumb"""
        # Category is the last item in breadcrumb before the item page
        # Format: Root » Scrolls » Dice
        breadcrumb_links = self.find_elements("table.stdtbl tr td[colspan='2'] a")
        if len(breadcrumb_links) >= 2:
            # Return the last category (not Root)
            return breadcrumb_links[-1].get_text(strip=True)
        return ""

    def _extract_description(self) -> str:
        """Extract item description/stats"""
        # Description is in: <span class="item-stats">...</span>
        desc = self.get_text(".item-stats")
        return desc.strip() if desc else ""

    def _extract_price_data(self) -> List[Dict[str, Any]]:
        """
        Extract price information from ffxiah.com sales history

        Returns:
            List of price data dictionaries
        """
        prices = []

        # Extract median price
        median_text = ""
        for row in self.find_elements("table.stdtbl tr"):
            cells = row.find_all("td")
            if len(cells) >= 2 and cells[0].get_text(strip=True) == "Median":
                median_text = cells[1].get_text(strip=True)
                break

        # Extract sales history from table.tbl-sales
        sales_rows = self.find_elements("table.tbl-sales tr.sales-row")
        for row in sales_rows:
            cells = row.find_all("td")
            if len(cells) >= 4:
                price_entry = {
                    "date": cells[0].get_text(strip=True),
                    "seller": cells[1].get_text(strip=True),
                    "buyer": cells[2].get_text(strip=True),
                    "price": self._parse_price(cells[3].get_text(strip=True)),
                }
                prices.append(price_entry)

        return prices

    def _extract_stock_data(self) -> Dict[str, Any]:
        """
        Extract stock information and price statistics

        Returns:
            Dictionary with stock count and price statistics
        """
        stock_data = {
            "current_stock": 0,
            "median_price": 0,
            "min_price": 0,
            "max_price": 0,
            "average_price": 0,
            "last_price": 0,
            "sales_rate": "",
            "sales_per_day": 0.0,
        }

        # Extract current stock
        stock_span = self.soup.find("span", class_="stock")
        if stock_span:
            stock_data["current_stock"] = self._parse_number(stock_span.get_text(strip=True))

        # Extract sales rate
        rate_span = self.soup.find("span", class_="sales-rate")
        if rate_span:
            stock_data["sales_rate"] = rate_span.get_text(strip=True)

        # Extract sales per day
        sales_per_day_span = self.soup.find("span", id="sales-per-day")
        if sales_per_day_span:
            try:
                stock_data["sales_per_day"] = float(sales_per_day_span.get_text(strip=True))
            except ValueError:
                pass

        # Extract price statistics from the calculations table
        calc_table = self.soup.find("table", class_="tbl-item-calcs")
        if calc_table:
            for row in calc_table.find_all("tr"):
                cells = row.find_all("td")
                if len(cells) >= 2:
                    label = cells[0].get_text(strip=True)
                    value = self._parse_price(cells[1].get_text(strip=True))

                    if label == "Max":
                        stock_data["max_price"] = value
                    elif label == "Min":
                        stock_data["min_price"] = value
                    elif label == "Average":
                        stock_data["average_price"] = value
                    elif label == "Last":
                        stock_data["last_price"] = value

        # Extract median price
        for row in self.find_elements("table.stdtbl tr"):
            cells = row.find_all("td")
            if len(cells) >= 2 and cells[0].get_text(strip=True) == "Median":
                stock_data["median_price"] = self._parse_price(cells[1].get_text(strip=True))
                break

        return stock_data

    def _extract_server_data(self) -> List[str]:
        """
        Extract list of available servers

        Returns:
            List of unique server names from the server select dropdown
        """
        servers = []
        server_select = self.soup.find("select", id="ffxi-main-server-select")
        if server_select:
            for option in server_select.find_all("option"):
                server_name = option.get_text(strip=True)
                if server_name and server_name != "Inactive":
                    servers.append(server_name)

        # Remove duplicates while preserving order
        seen = set()
        unique_servers = []
        for server in servers:
            if server not in seen:
                seen.add(server)
                unique_servers.append(server)

        return unique_servers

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

    def _extract_vendor_prices(self) -> List[Dict[str, Any]]:
        """
        Extract NPC vendor prices from the bazaar table

        Returns:
            List of vendor dictionaries with name, zone, and price
        """
        vendors = []

        # Find the vendor prices table
        vendor_table = self.soup.find("table", class_="tbl-item-bazaar")
        if not vendor_table:
            return vendors

        # Skip header rows and extract vendor data
        for row in vendor_table.find_all("tr"):
            cells = row.find_all("td")
            if len(cells) >= 3:
                # Skip header row
                if cells[0].get_text(strip=True) in ["Name", "Vendor Prices"]:
                    continue

                vendor = {
                    "npc_name": cells[0].get_text(strip=True),
                    "zone": cells[1].get_text(strip=True),
                    "price": self._parse_price(cells[2].get_text(strip=True)),
                }

                # Only add if we have valid data
                if vendor["npc_name"] and vendor["zone"]:
                    vendors.append(vendor)

        return vendors

    def _extract_external_links(self) -> Dict[str, str]:
        """
        Extract external wiki/database links

        Returns:
            Dictionary with wiki names as keys and URLs as values
        """
        links = {}

        # Find the Info row that contains external links
        for row in self.find_elements("table.stdtbl tr"):
            cells = row.find_all("td")
            if len(cells) >= 2 and cells[0].get_text(strip=True) == "Info":
                # Extract all links from the second cell
                for link in cells[1].find_all("a", href=True):
                    link_text = link.get_text(strip=True)
                    link_url = link["href"]

                    # Map link text to standardized names
                    if "Wiki" in link_text and "BG" in link_text:
                        links["bg_wiki"] = link_url
                    elif "Wiki" in link_text or "clopedia" in link_text:
                        links["ffxiclopedia"] = link_url
                    elif "FFXIDB" in link_text:
                        links["ffxidb"] = link_url

        return links

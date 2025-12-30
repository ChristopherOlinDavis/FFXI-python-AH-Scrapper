"""Parser for FFXI Wiki pages (BG Wiki and FFXIclopedia)"""

from typing import Dict, List, Optional, Any
from loguru import logger

from .html_parser import HTMLParser


class WikiParser(HTMLParser):
    """Parser for FFXI wiki pages to extract acquisition and crafting data"""

    def __init__(self, html: str, wiki_type: str = "bg_wiki"):
        """
        Initialize the wiki parser

        Args:
            html: HTML content of a wiki page
            wiki_type: Type of wiki ('bg_wiki' or 'ffxiclopedia')
        """
        super().__init__(html)
        self.wiki_type = wiki_type

    def extract_acquisition_data(self) -> Dict[str, Any]:
        """
        Extract comprehensive acquisition data from wiki

        Returns:
            Dictionary containing all acquisition methods, costs, and effort
        """
        try:
            acquisition_data = {
                "wiki_source": self.wiki_type,
                "obtained_from": self._extract_obtained_from(),
                "crafted_from": self._extract_crafting_recipe(),
                "purchased_from": self._extract_npc_vendors(),
                "dropped_by": self._extract_drop_sources(),
                "quest_reward": self._extract_quest_info(),
                "cost_analysis": self._calculate_cost_analysis(),
            }

            logger.debug(f"Extracted acquisition data from {self.wiki_type}")
            return acquisition_data

        except Exception as e:
            logger.error(f"Error extracting acquisition data from {self.wiki_type}: {str(e)}")
            return {}

    def _extract_obtained_from(self) -> List[str]:
        """
        Extract general methods of obtaining the item

        Returns:
            List of acquisition methods
        """
        methods = []

        # Look for common wiki sections
        section_headers = [
            "Obtained From",
            "How to Obtain",
            "Acquisition",
            "Sources",
        ]

        for header_text in section_headers:
            # Try to find the section
            if self.wiki_type == "bg_wiki":
                # BG Wiki uses specific HTML structure
                section = self._find_bg_wiki_section(header_text)
            else:
                # FFXIclopedia uses MediaWiki structure
                section = self._find_mediawiki_section(header_text)

            if section:
                # Extract list items from the section
                for li in section.find_all("li"):
                    method = li.get_text(strip=True)
                    if method:
                        methods.append(method)

        return methods

    def _extract_crafting_recipe(self) -> Dict[str, Any]:
        """
        Extract crafting recipe information

        Returns:
            Dictionary with crafting details including materials and cost
        """
        recipe_data = {
            "is_craftable": False,
            "craft_type": None,
            "skill_level": None,
            "materials": [],
            "yield": 1,
            "crystal": None,
            "estimated_material_cost": 0,
        }

        # Look for synthesis/recipe section
        if self.wiki_type == "bg_wiki":
            recipe_section = self._find_bg_wiki_section("Synthesis")
        else:
            recipe_section = self._find_mediawiki_section("Synthesis Recipes")

        if not recipe_section:
            return recipe_data

        recipe_data["is_craftable"] = True

        # Extract materials
        materials = []
        for li in recipe_section.find_all("li"):
            material_text = li.get_text(strip=True)
            # Parse format like "1x Fire Crystal" or "3x Oak Log"
            if "x" in material_text or material_text:
                materials.append(material_text)

        recipe_data["materials"] = materials

        # Try to find craft type and skill level
        text = recipe_section.get_text()
        if "Goldsmithing" in text:
            recipe_data["craft_type"] = "Goldsmithing"
        elif "Smithing" in text:
            recipe_data["craft_type"] = "Smithing"
        elif "Woodworking" in text:
            recipe_data["craft_type"] = "Woodworking"
        elif "Alchemy" in text:
            recipe_data["craft_type"] = "Alchemy"
        elif "Cooking" in text:
            recipe_data["craft_type"] = "Cooking"
        elif "Clothcraft" in text:
            recipe_data["craft_type"] = "Clothcraft"
        elif "Leathercraft" in text:
            recipe_data["craft_type"] = "Leathercraft"
        elif "Bonecraft" in text:
            recipe_data["craft_type"] = "Bonecraft"

        return recipe_data

    def _extract_npc_vendors(self) -> List[Dict[str, Any]]:
        """
        Extract NPC vendor information

        Returns:
            List of vendors with name, location, and price
        """
        vendors = []

        # For BG Wiki, look for the vendor table directly in the main content
        if self.wiki_type == "bg_wiki":
            # BG Wiki uses a sortable table with "Purchased From..." header
            for table in self.soup.find_all("table"):
                # Look for header with "Purchased From"
                header = table.find("th", string=lambda text: text and "Purchased From" in text)
                if header:
                    # Get the tbody after this header
                    tbody = table.find("tbody")
                    if tbody:
                        for row in tbody.find_all("tr"):
                            # Try different cell class patterns
                            cells = row.find_all("td", class_="item-info-body")
                            if not cells:
                                cells = row.find_all("td")

                            if len(cells) >= 3:
                                npc_name = cells[0].get_text(strip=True)
                                zone = cells[1].get_text(strip=True)
                                price_text = cells[2].get_text(strip=True)

                                if npc_name and zone and npc_name != "NPC Name":
                                    vendors.append({
                                        "npc_name": npc_name,
                                        "location": zone,
                                        "price": price_text
                                    })
        else:
            # FFXIclopedia uses MediaWiki structure
            vendor_section = self._find_mediawiki_section("Sold By")
            if vendor_section:
                # Extract vendor information from tables or lists
                for row in vendor_section.find_all("tr"):
                    cells = row.find_all("td")
                    if len(cells) >= 2:
                        vendor = {
                            "npc_name": cells[0].get_text(strip=True),
                            "location": cells[1].get_text(strip=True) if len(cells) > 1 else "",
                            "price": cells[2].get_text(strip=True) if len(cells) > 2 else "",
                        }
                        vendors.append(vendor)

                # Also check for list format
                for li in vendor_section.find_all("li"):
                    vendor_text = li.get_text(strip=True)
                    if vendor_text:
                        vendors.append({"info": vendor_text})

        return vendors

    def _extract_drop_sources(self) -> List[Dict[str, Any]]:
        """
        Extract monster drop information

        Returns:
            List of monsters with location and drop rate
        """
        drops = []

        # Look for drop section
        if self.wiki_type == "bg_wiki":
            drop_section = self._find_bg_wiki_section("Dropped By")
        else:
            drop_section = self._find_mediawiki_section("Dropped From")

        if not drop_section:
            return drops

        # Extract drop information
        for li in drop_section.find_all("li"):
            drop_text = li.get_text(strip=True)
            if drop_text:
                # Try to parse monster name and location
                drop_info = {"info": drop_text}

                # Look for rate information (e.g., "10%", "Common", "Rare")
                if "%" in drop_text:
                    drop_info["has_rate"] = True

                drops.append(drop_info)

        # Also check for tables
        for table in drop_section.find_all("table"):
            for row in table.find_all("tr"):
                cells = row.find_all("td")
                if len(cells) >= 2:
                    drop = {
                        "monster": cells[0].get_text(strip=True),
                        "location": cells[1].get_text(strip=True) if len(cells) > 1 else "",
                        "rate": cells[2].get_text(strip=True) if len(cells) > 2 else "",
                    }
                    drops.append(drop)

        return drops

    def _extract_quest_info(self) -> List[Dict[str, Any]]:
        """
        Extract quest reward information

        Returns:
            List of quests that reward this item
        """
        quests = []

        # Look for quest section
        section_headers = ["Quest", "Quest Reward", "Reward From"]

        for header in section_headers:
            if self.wiki_type == "bg_wiki":
                quest_section = self._find_bg_wiki_section(header)
            else:
                quest_section = self._find_mediawiki_section(header)

            if quest_section:
                for li in quest_section.find_all("li"):
                    quest_text = li.get_text(strip=True)
                    if quest_text:
                        quests.append({"quest_name": quest_text})

        return quests

    def _calculate_cost_analysis(self) -> Dict[str, Any]:
        """
        Calculate estimated cost and effort analysis

        Returns:
            Dictionary with cost estimates and effort ratings
        """
        analysis = {
            "cheapest_method": None,
            "estimated_cost": None,
            "effort_rating": None,
            "farmability": None,
        }

        # This would be calculated based on the extracted data
        # For now, return placeholder
        return analysis

    def _find_bg_wiki_section(self, header_text: str):
        """Find a section in BG Wiki HTML structure"""
        # First look in the main content area (mw-parser-output)
        content_div = self.soup.find("div", class_="mw-parser-output")
        if not content_div:
            content_div = self.soup

        # BG Wiki typically uses h2/h3 with specific IDs or text
        for header in content_div.find_all(["h2", "h3", "h4"]):
            header_text_content = header.get_text(strip=True)
            # Skip navigation items - they contain "»" or are in sidebars
            if "»" in header_text_content or header.find_parent(["nav", "aside"]):
                continue

            if header_text.lower() in header_text_content.lower():
                # Get the content after this header until next header
                section_content = []
                for sibling in header.find_next_siblings():
                    if sibling.name in ["h2", "h3", "h4"]:
                        break
                    section_content.append(sibling)

                # Create a container for the section content
                if section_content:
                    from bs4 import BeautifulSoup

                    section_html = "".join(str(tag) for tag in section_content)
                    return BeautifulSoup(section_html, "lxml")

        return None

    def _find_mediawiki_section(self, header_text: str):
        """Find a section in MediaWiki HTML structure (FFXIclopedia)"""
        # MediaWiki uses span.mw-headline for section headers
        for span in self.soup.find_all("span", class_="mw-headline"):
            if header_text.lower() in span.get_text().lower():
                # Get the parent heading
                header = span.find_parent(["h2", "h3", "h4"])
                if header:
                    # Get content until next header
                    section_content = []
                    for sibling in header.find_next_siblings():
                        if sibling.name in ["h2", "h3", "h4"]:
                            break
                        section_content.append(sibling)

                    if section_content:
                        from bs4 import BeautifulSoup

                        section_html = "".join(str(tag) for tag in section_content)
                        return BeautifulSoup(section_html, "lxml")

        return None

"""
Tests for HTML parser functionality
"""

import pytest
from bs4 import BeautifulSoup
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from ffxi_ah_scraper.parsers.html_parser import HTMLParser


class TestHTMLParser:
    """Test cases for HTMLParser class"""

    @pytest.fixture
    def sample_html(self):
        """Sample HTML for testing"""
        return """
        <html>
            <body>
                <h1 class="item-name">Fire Crystal</h1>
                <div class="item-category">Crystals</div>
                <table class="price-table">
                    <thead>
                        <tr>
                            <th>Server</th>
                            <th>Price</th>
                            <th>Stock</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td>Bahamut</td>
                            <td>1500</td>
                            <td>100</td>
                        </tr>
                        <tr>
                            <td>Asura</td>
                            <td>1200</td>
                            <td>50</td>
                        </tr>
                    </tbody>
                </table>
            </body>
        </html>
        """

    def test_parser_initialization(self, sample_html):
        """Test that parser initializes correctly"""
        parser = HTMLParser(sample_html)
        assert parser.soup is not None
        assert isinstance(parser.soup, BeautifulSoup)

    def test_find_element(self, sample_html):
        """Test finding a single element"""
        parser = HTMLParser(sample_html)
        element = parser.find_element("h1.item-name")
        assert element is not None
        assert element.get_text(strip=True) == "Fire Crystal"

    def test_find_elements(self, sample_html):
        """Test finding multiple elements"""
        parser = HTMLParser(sample_html)
        rows = parser.find_elements("tbody tr")
        assert len(rows) == 2

    def test_get_text(self, sample_html):
        """Test getting text from element"""
        parser = HTMLParser(sample_html)
        text = parser.get_text("h1.item-name")
        assert text == "Fire Crystal"

    def test_get_text_default(self, sample_html):
        """Test get_text returns default when element not found"""
        parser = HTMLParser(sample_html)
        text = parser.get_text(".nonexistent", default="Not Found")
        assert text == "Not Found"

    def test_extract_table_data(self, sample_html):
        """Test extracting data from table"""
        parser = HTMLParser(sample_html)
        table_data = parser.extract_table_data(".price-table")

        assert len(table_data) == 2
        assert table_data[0]["Server"] == "Bahamut"
        assert table_data[0]["Price"] == "1500"
        assert table_data[1]["Server"] == "Asura"

    def test_has_element(self, sample_html):
        """Test checking element existence"""
        parser = HTMLParser(sample_html)
        assert parser.has_element("h1.item-name") is True
        assert parser.has_element(".nonexistent") is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

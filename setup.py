"""Setup script for FFXI AH Scraper"""

from setuptools import setup, find_packages
from pathlib import Path

# Read the README file
this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text()

setup(
    name="ffxi-ah-scraper",
    version="0.1.0",
    author="Your Name",
    author_email="your.email@example.com",
    description="A Python scraper for FFXI Auction House data collection",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/FFXI-python-AH-Scrapper",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.8",
    install_requires=[
        "selenium>=4.16.0",
        "playwright>=1.40.0",
        "beautifulsoup4>=4.12.2",
        "lxml>=4.9.3",
        "requests>=2.31.0",
        "pandas>=2.1.4",
        "numpy>=1.26.2",
        "python-dotenv>=1.0.0",
        "pyyaml>=6.0.1",
        "loguru>=0.7.2",
        "typing-extensions>=4.9.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.4.3",
            "black>=23.12.1",
            "flake8>=7.0.0",
            "mypy>=1.7.1",
        ],
    },
    entry_points={
        "console_scripts": [
            "ffxi-scraper=main:main",
        ],
    },
)

"""Base data exporter class"""

from abc import ABC, abstractmethod
from typing import Dict, List, Any
from pathlib import Path
from loguru import logger


class DataExporter(ABC):
    """Abstract base class for data exporters"""

    def __init__(self, output_dir: str = "data/processed"):
        """
        Initialize the exporter

        Args:
            output_dir: Directory to save exported files
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"Initialized {self.__class__.__name__} with output dir: {output_dir}")

    @abstractmethod
    def export(self, data: List[Dict[str, Any]], filename: str) -> bool:
        """
        Export data to a file

        Args:
            data: List of dictionaries containing the data
            filename: Name of the output file (without extension)

        Returns:
            bool: True if export was successful, False otherwise
        """
        pass

    @abstractmethod
    def export_single(self, data: Dict[str, Any], filename: str) -> bool:
        """
        Export a single data record to a file

        Args:
            data: Dictionary containing the data
            filename: Name of the output file (without extension)

        Returns:
            bool: True if export was successful, False otherwise
        """
        pass

    def get_file_path(self, filename: str, extension: str) -> Path:
        """
        Get the full file path with extension

        Args:
            filename: Base filename
            extension: File extension (with or without dot)

        Returns:
            Path object for the file
        """
        if not extension.startswith("."):
            extension = f".{extension}"

        if not filename.endswith(extension):
            filename = f"{filename}{extension}"

        return self.output_dir / filename

    def validate_data(self, data: Any) -> bool:
        """
        Validate data before export

        Args:
            data: Data to validate

        Returns:
            bool: True if data is valid, False otherwise
        """
        if not data:
            logger.warning("No data to export")
            return False

        if isinstance(data, list):
            if not all(isinstance(item, dict) for item in data):
                logger.error("All items in list must be dictionaries")
                return False

        elif not isinstance(data, dict):
            logger.error("Data must be a dictionary or list of dictionaries")
            return False

        return True

"""JSON data exporter"""

import json
from typing import Dict, List, Any
from loguru import logger

from .data_exporter import DataExporter


class JSONExporter(DataExporter):
    """Exporter for JSON format"""

    def __init__(self, output_dir: str = "data/processed", indent: int = 2):
        """
        Initialize JSON exporter

        Args:
            output_dir: Directory to save exported files
            indent: JSON indentation level (None for compact)
        """
        super().__init__(output_dir)
        self.indent = indent

    def export(self, data: List[Dict[str, Any]], filename: str) -> bool:
        """
        Export data to a JSON file

        Args:
            data: List of dictionaries containing the data
            filename: Name of the output file (without extension)

        Returns:
            bool: True if export was successful, False otherwise
        """
        if not self.validate_data(data):
            return False

        try:
            file_path = self.get_file_path(filename, ".json")

            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=self.indent, ensure_ascii=False)

            logger.success(f"Exported {len(data)} records to {file_path}")
            return True

        except Exception as e:
            logger.error(f"Error exporting to JSON: {str(e)}")
            return False

    def export_single(self, data: Dict[str, Any], filename: str) -> bool:
        """
        Export a single data record to a JSON file

        Args:
            data: Dictionary containing the data
            filename: Name of the output file (without extension)

        Returns:
            bool: True if export was successful, False otherwise
        """
        if not self.validate_data(data):
            return False

        try:
            file_path = self.get_file_path(filename, ".json")

            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=self.indent, ensure_ascii=False)

            logger.success(f"Exported record to {file_path}")
            return True

        except Exception as e:
            logger.error(f"Error exporting to JSON: {str(e)}")
            return False

    def append(self, data: Dict[str, Any], filename: str) -> bool:
        """
        Append data to an existing JSON file (array format)

        Args:
            data: Dictionary containing the data to append
            filename: Name of the output file (without extension)

        Returns:
            bool: True if append was successful, False otherwise
        """
        if not self.validate_data(data):
            return False

        try:
            file_path = self.get_file_path(filename, ".json")

            # Read existing data if file exists
            existing_data = []
            if file_path.exists():
                with open(file_path, "r", encoding="utf-8") as f:
                    existing_data = json.load(f)

                if not isinstance(existing_data, list):
                    logger.error("Existing file does not contain a JSON array")
                    return False

            # Append new data
            existing_data.append(data)

            # Write back to file
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(existing_data, f, indent=self.indent, ensure_ascii=False)

            logger.success(f"Appended record to {file_path}")
            return True

        except Exception as e:
            logger.error(f"Error appending to JSON: {str(e)}")
            return False

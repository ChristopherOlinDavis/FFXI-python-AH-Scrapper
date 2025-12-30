"""CSV data exporter"""

import csv
from typing import Dict, List, Any
from loguru import logger
import pandas as pd

from .data_exporter import DataExporter


class CSVExporter(DataExporter):
    """Exporter for CSV format"""

    def __init__(self, output_dir: str = "data/processed"):
        """
        Initialize CSV exporter

        Args:
            output_dir: Directory to save exported files
        """
        super().__init__(output_dir)

    def export(self, data: List[Dict[str, Any]], filename: str) -> bool:
        """
        Export data to a CSV file using pandas

        Args:
            data: List of dictionaries containing the data
            filename: Name of the output file (without extension)

        Returns:
            bool: True if export was successful, False otherwise
        """
        if not self.validate_data(data):
            return False

        try:
            file_path = self.get_file_path(filename, ".csv")

            # Use pandas for easier handling of nested data
            df = pd.DataFrame(data)

            # Flatten nested structures if needed
            df = self._flatten_dataframe(df)

            df.to_csv(file_path, index=False, encoding="utf-8")

            logger.success(f"Exported {len(data)} records to {file_path}")
            return True

        except Exception as e:
            logger.error(f"Error exporting to CSV: {str(e)}")
            return False

    def export_single(self, data: Dict[str, Any], filename: str) -> bool:
        """
        Export a single data record to a CSV file

        Args:
            data: Dictionary containing the data
            filename: Name of the output file (without extension)

        Returns:
            bool: True if export was successful, False otherwise
        """
        return self.export([data], filename)

    def append(self, data: Dict[str, Any], filename: str) -> bool:
        """
        Append data to an existing CSV file

        Args:
            data: Dictionary containing the data to append
            filename: Name of the output file (without extension)

        Returns:
            bool: True if append was successful, False otherwise
        """
        if not self.validate_data(data):
            return False

        try:
            file_path = self.get_file_path(filename, ".csv")

            # Flatten the data
            flat_data = self._flatten_dict(data)

            # Check if file exists to determine if we need headers
            file_exists = file_path.exists()

            with open(file_path, "a", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=flat_data.keys())

                if not file_exists:
                    writer.writeheader()

                writer.writerow(flat_data)

            logger.success(f"Appended record to {file_path}")
            return True

        except Exception as e:
            logger.error(f"Error appending to CSV: {str(e)}")
            return False

    def _flatten_dict(self, data: Dict[str, Any], parent_key: str = "", sep: str = "_") -> Dict[str, Any]:
        """
        Flatten a nested dictionary

        Args:
            data: Dictionary to flatten
            parent_key: Parent key for nested items
            sep: Separator for nested keys

        Returns:
            Flattened dictionary
        """
        items = []
        for k, v in data.items():
            new_key = f"{parent_key}{sep}{k}" if parent_key else k

            if isinstance(v, dict):
                items.extend(self._flatten_dict(v, new_key, sep=sep).items())
            elif isinstance(v, list):
                # Convert lists to comma-separated strings
                items.append((new_key, ", ".join(map(str, v))))
            else:
                items.append((new_key, v))

        return dict(items)

    def _flatten_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Flatten nested structures in a DataFrame

        Args:
            df: DataFrame to flatten

        Returns:
            Flattened DataFrame
        """
        # Find columns with complex data types
        for col in df.columns:
            if df[col].dtype == object:
                # Check if column contains lists or dicts
                sample = df[col].iloc[0] if len(df) > 0 else None

                if isinstance(sample, list):
                    # Convert lists to comma-separated strings
                    df[col] = df[col].apply(lambda x: ", ".join(map(str, x)) if isinstance(x, list) else x)

                elif isinstance(sample, dict):
                    # Flatten dictionaries into separate columns
                    flattened = pd.json_normalize(df[col])
                    flattened.columns = [f"{col}_{subcol}" for subcol in flattened.columns]
                    df = pd.concat([df.drop(columns=[col]), flattened], axis=1)

        return df

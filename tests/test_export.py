"""
Unit tests for the export module of SpaceSense.

Tests DataExporter for CSV and JSON export functionality.
"""

import csv
import json
import os
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from spacesense.export import DataExporter


class TestDataExporter(unittest.TestCase):
    """Tests for the DataExporter class."""

    def setUp(self) -> None:
        """Set up test fixtures with a temporary output directory."""
        self.temp_dir = tempfile.mkdtemp()
        self.exporter = DataExporter(output_dir=self.temp_dir, default_format="csv")

        self.sample_signal_data = [
            {"raw": -55.0, "filtered": -55.0, "smoothed": -55.0, "normalized": 0.5, "timestamp": 1000.0},
            {"raw": -56.0, "filtered": -56.0, "smoothed": -55.3, "normalized": 0.48, "timestamp": 1001.0},
            {"raw": -54.0, "filtered": -54.0, "smoothed": -54.8, "normalized": 0.52, "timestamp": 1002.0},
        ]

        self.sample_analysis = {
            "count": 3.0,
            "mean": -55.0,
            "std": 0.5,
            "variance": 0.25,
            "min": -56.0,
            "max": -54.0,
        }

        self.sample_alerts = [
            {"level": "info", "rule_name": "test_rule", "message": "Test alert", "timestamp": 1000.0},
            {"level": "warning", "rule_name": "test_rule2", "message": "Warning alert", "timestamp": 1001.0},
        ]

    def tearDown(self) -> None:
        """Clean up temporary files."""
        import shutil
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)

    def test_export_signal_csv(self) -> None:
        """Test exporting signal data as CSV."""
        path = self.exporter.export_signal_data(self.sample_signal_data, "test_signal.csv")
        self.assertTrue(os.path.exists(path))

        with open(path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            self.assertEqual(len(rows), 3)
            self.assertIn("raw", rows[0])
            self.assertIn("smoothed", rows[0])

    def test_export_signal_json(self) -> None:
        """Test exporting signal data as JSON."""
        path = self.exporter.export_signal_data(
            self.sample_signal_data, "test_signal.json", fmt="json"
        )
        self.assertTrue(os.path.exists(path))

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            self.assertEqual(len(data), 3)

    def test_export_analysis_csv(self) -> None:
        """Test exporting analysis results as CSV."""
        path = self.exporter.export_analysis(self.sample_analysis, "test_analysis.csv")
        self.assertTrue(os.path.exists(path))

        with open(path, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            rows = list(reader)
            self.assertGreater(len(rows), 1)
            self.assertEqual(rows[0], ["metric", "value"])

    def test_export_analysis_json(self) -> None:
        """Test exporting analysis results as JSON."""
        path = self.exporter.export_analysis(
            self.sample_analysis, "test_analysis.json", fmt="json"
        )
        self.assertTrue(os.path.exists(path))

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            self.assertIn("mean", data)

    def test_export_alerts_csv(self) -> None:
        """Test exporting alerts as CSV."""
        path = self.exporter.export_alerts(self.sample_alerts, "test_alerts.csv")
        self.assertTrue(os.path.exists(path))

        with open(path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            self.assertEqual(len(rows), 2)

    def test_export_alerts_json(self) -> None:
        """Test exporting alerts as JSON."""
        path = self.exporter.export_alerts(
            self.sample_alerts, "test_alerts.json", fmt="json"
        )
        self.assertTrue(os.path.exists(path))

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            self.assertEqual(len(data), 2)

    def test_export_stats_csv(self) -> None:
        """Test exporting statistics as CSV."""
        path = self.exporter.export_stats(self.sample_analysis, "test_stats.csv")
        self.assertTrue(os.path.exists(path))

    def test_export_stats_json(self) -> None:
        """Test exporting statistics as JSON."""
        path = self.exporter.export_stats(
            self.sample_analysis, "test_stats.json", fmt="json"
        )
        self.assertTrue(os.path.exists(path))

    def test_export_report(self) -> None:
        """Test exporting a comprehensive report."""
        sections = {
            "signal": self.sample_signal_data,
            "analysis": self.sample_analysis,
            "alerts": self.sample_alerts,
        }
        path = self.exporter.export_report(sections, "test_report.json")
        self.assertTrue(os.path.exists(path))

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            self.assertIn("generated_at", data)
            self.assertIn("sections", data)
            self.assertIn("signal", data["sections"])

    def test_auto_filename(self) -> None:
        """Test auto-generated filenames."""
        path = self.exporter.export_signal_data(self.sample_signal_data)
        self.assertTrue(os.path.exists(path))
        self.assertIn("signal_data_", os.path.basename(path))
        self.assertTrue(path.endswith(".csv"))

    def test_export_empty_signal_data(self) -> None:
        """Test exporting empty signal data."""
        path = self.exporter.export_signal_data([], "empty.csv")
        self.assertTrue(os.path.exists(path))

        with open(path, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            rows = list(reader)
            self.assertEqual(len(rows), 1)  # Header only

    def test_export_empty_alerts(self) -> None:
        """Test exporting empty alert list."""
        path = self.exporter.export_alerts([], "empty_alerts.csv")
        self.assertTrue(os.path.exists(path))

    def test_default_format(self) -> None:
        """Test that default format is used when not specified."""
        exporter = DataExporter(output_dir=self.temp_dir, default_format="json")
        path = exporter.export_signal_data(self.sample_signal_data)
        self.assertTrue(path.endswith(".json"))

    def test_output_directory_creation(self) -> None:
        """Test that output directory is created if it doesn't exist."""
        new_dir = os.path.join(self.temp_dir, "subdir", "nested")
        exporter = DataExporter(output_dir=new_dir)
        self.assertTrue(os.path.exists(new_dir))

    def test_get_export_list(self) -> None:
        """Test listing exported files."""
        self.exporter.export_signal_data(self.sample_signal_data, "file1.csv")
        self.exporter.export_analysis(self.sample_analysis, "file2.csv")

        file_list = self.exporter.get_export_list()
        self.assertIn("file1.csv", file_list)
        self.assertIn("file2.csv", file_list)

    def test_get_export_list_empty(self) -> None:
        """Test listing files in empty directory."""
        file_list = self.exporter.get_export_list()
        self.assertEqual(len(file_list), 0)

    def test_nested_dict_flattening(self) -> None:
        """Test that nested dictionaries are properly flattened in CSV."""
        nested_data = {
            "level1": {
                "level2": {
                    "value": 42.0,
                },
            },
            "simple": 1.0,
        }
        path = self.exporter.export_stats(nested_data, "nested.csv")
        self.assertTrue(os.path.exists(path))

        with open(path, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            rows = list(reader)
            # Check that nested keys are flattened
            keys = [row[0] for row in rows[1:]]
            self.assertIn("level1.level2.value", keys)
            self.assertIn("simple", keys)

    def test_timestamp_formatting_in_csv(self) -> None:
        """Test that timestamps are formatted as human-readable strings in CSV."""
        path = self.exporter.export_signal_data(self.sample_signal_data, "ts_test.csv")

        with open(path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                ts = row["timestamp"]
                # Should be formatted, not a raw float
                self.assertNotIn(".", ts)  # No decimal point in date format

    def test_json_export_with_non_serializable(self) -> None:
        """Test JSON export handles non-serializable types gracefully."""
        data = {"value": float("inf"), "nan_value": float("nan")}
        path = self.exporter.export_analysis(data, "non_serial.json", fmt="json")
        self.assertTrue(os.path.exists(path))

        # Should not raise an error
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
            self.assertIn("value", content)


if __name__ == "__main__":
    unittest.main()

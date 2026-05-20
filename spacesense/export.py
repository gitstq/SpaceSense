"""
Data export module for SpaceSense.

Provides CSV and JSON export capabilities for signal data, analysis results,
alert records, and statistical reports.
"""

import csv
import io
import json
import os
import time
from typing import Any, Dict, List, Optional


class DataExporter:
    """Data export handler for SpaceSense.

    Supports exporting data in CSV and JSON formats. Can export raw signal
    data, analysis results, alert records, and statistical summaries.

    Example::

        >>> exporter = DataExporter(output_dir="./exports")
        >>> exporter.export_csv(signal_data, "raw_signals.csv")
        >>> exporter.export_json(analysis_results, "analysis.json")
    """

    def __init__(
        self,
        output_dir: str = "./exports",
        default_format: str = "csv",
    ) -> None:
        """Initialize the DataExporter.

        Args:
            output_dir: Directory where exported files will be saved.
            default_format: Default export format ('csv' or 'json').
        """
        self.output_dir = output_dir
        self.default_format = default_format

        # Ensure output directory exists
        os.makedirs(self.output_dir, exist_ok=True)

    def export_signal_data(
        self,
        data: List[Dict[str, Any]],
        filename: Optional[str] = None,
        fmt: Optional[str] = None,
    ) -> str:
        """Export raw or processed signal data.

        Args:
            data: List of signal sample dictionaries. Each dict should have
                  at least 'raw', 'smoothed', and 'timestamp' keys.
            filename: Output filename. Auto-generated if None.
            fmt: Export format ('csv' or 'json'). Uses default if None.

        Returns:
            Path to the exported file.
        """
        format_type = fmt or self.default_format
        if filename is None:
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filename = f"signal_data_{timestamp}.{format_type}"

        filepath = os.path.join(self.output_dir, filename)

        if format_type == "json":
            return self._export_json(data, filepath)
        else:
            return self._export_signal_csv(data, filepath)

    def export_analysis(
        self,
        analysis: Dict[str, Any],
        filename: Optional[str] = None,
        fmt: Optional[str] = None,
    ) -> str:
        """Export analysis results.

        Args:
            analysis: Analysis results dictionary.
            filename: Output filename. Auto-generated if None.
            fmt: Export format ('csv' or 'json'). Uses default if None.

        Returns:
            Path to the exported file.
        """
        format_type = fmt or self.default_format
        if filename is None:
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filename = f"analysis_{timestamp}.{format_type}"

        filepath = os.path.join(self.output_dir, filename)

        if format_type == "json":
            return self._export_json(analysis, filepath)
        else:
            return self._export_analysis_csv(analysis, filepath)

    def export_alerts(
        self,
        alerts: List[Dict[str, Any]],
        filename: Optional[str] = None,
        fmt: Optional[str] = None,
    ) -> str:
        """Export alert history.

        Args:
            alerts: List of alert dictionaries.
            filename: Output filename. Auto-generated if None.
            fmt: Export format ('csv' or 'json'). Uses default if None.

        Returns:
            Path to the exported file.
        """
        format_type = fmt or self.default_format
        if filename is None:
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filename = f"alerts_{timestamp}.{format_type}"

        filepath = os.path.join(self.output_dir, filename)

        if format_type == "json":
            return self._export_json(alerts, filepath)
        else:
            return self._export_alerts_csv(alerts, filepath)

    def export_stats(
        self,
        stats: Dict[str, Any],
        filename: Optional[str] = None,
        fmt: Optional[str] = None,
    ) -> str:
        """Export statistical summary.

        Args:
            stats: Statistics dictionary.
            filename: Output filename. Auto-generated if None.
            fmt: Export format ('csv' or 'json'). Uses default if None.

        Returns:
            Path to the exported file.
        """
        format_type = fmt or self.default_format
        if filename is None:
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filename = f"stats_{timestamp}.{format_type}"

        filepath = os.path.join(self.output_dir, filename)

        if format_type == "json":
            return self._export_json(stats, filepath)
        else:
            return self._export_stats_csv(stats, filepath)

    def export_report(
        self,
        sections: Dict[str, Any],
        filename: Optional[str] = None,
    ) -> str:
        """Export a comprehensive report combining multiple data types.

        Args:
            sections: Dictionary mapping section names to data.
                      Keys become sections in the output.
            filename: Output filename. Auto-generated if None.

        Returns:
            Path to the exported JSON report file.
        """
        if filename is None:
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filename = f"report_{timestamp}.json"

        filepath = os.path.join(self.output_dir, filename)

        report = {
            "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "sections": sections,
        }

        return self._export_json(report, filepath)

    def _export_json(self, data: Any, filepath: str) -> str:
        """Export data as JSON.

        Args:
            data: Data to export.
            filepath: Output file path.

        Returns:
            Path to the exported file.
        """
        os.makedirs(os.path.dirname(filepath) if os.path.dirname(filepath) else ".", exist_ok=True)

        def default_serializer(obj: Any) -> Any:
            """Handle non-serializable types."""
            if hasattr(obj, "to_dict"):
                return obj.to_dict()
            if hasattr(obj, "__dict__"):
                return obj.__dict__
            return str(obj)

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False, default=default_serializer)

        return filepath

    def _export_signal_csv(self, data: List[Dict[str, Any]], filepath: str) -> str:
        """Export signal data as CSV.

        Args:
            data: List of signal sample dictionaries.
            filepath: Output file path.

        Returns:
            Path to the exported file.
        """
        os.makedirs(os.path.dirname(filepath) if os.path.dirname(filepath) else ".", exist_ok=True)

        if not data:
            # Write empty file with headers
            with open(filepath, "w", encoding="utf-8", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["timestamp", "raw", "filtered", "smoothed", "normalized"])
            return filepath

        # Determine available fields
        fieldnames = ["timestamp", "raw", "filtered", "smoothed", "normalized"]
        sample = data[0]
        for key in sample:
            if key not in fieldnames:
                fieldnames.append(key)

        with open(filepath, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
            writer.writeheader()

            for row in data:
                # Format timestamp
                formatted_row = dict(row)
                if "timestamp" in formatted_row:
                    ts = formatted_row["timestamp"]
                    if isinstance(ts, float):
                        formatted_row["timestamp"] = time.strftime(
                            "%Y-%m-%d %H:%M:%S", time.localtime(ts)
                        )
                writer.writerow(formatted_row)

        return filepath

    def _export_analysis_csv(self, analysis: Dict[str, Any], filepath: str) -> str:
        """Export analysis results as CSV.

        Args:
            analysis: Analysis results dictionary.
            filepath: Output file path.

        Returns:
            Path to the exported file.
        """
        os.makedirs(os.path.dirname(filepath) if os.path.dirname(filepath) else ".", exist_ok=True)

        with open(filepath, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["metric", "value"])

            if isinstance(analysis, dict):
                self._flatten_dict_to_csv(analysis, writer)
            else:
                writer.writerow(["result", str(analysis)])

        return filepath

    def _export_alerts_csv(self, alerts: List[Dict[str, Any]], filepath: str) -> str:
        """Export alert history as CSV.

        Args:
            alerts: List of alert dictionaries.
            filepath: Output file path.

        Returns:
            Path to the exported file.
        """
        os.makedirs(os.path.dirname(filepath) if os.path.dirname(filepath) else ".", exist_ok=True)

        if not alerts:
            with open(filepath, "w", encoding="utf-8", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["timestamp", "level", "rule_name", "message"])
            return filepath

        fieldnames = ["timestamp", "level", "rule_name", "message"]
        sample = alerts[0]
        for key in sample:
            if key not in fieldnames and key != "context":
                fieldnames.append(key)

        with open(filepath, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
            writer.writeheader()

            for alert in alerts:
                formatted = dict(alert)
                if "timestamp" in formatted:
                    ts = formatted["timestamp"]
                    if isinstance(ts, float):
                        formatted["timestamp"] = time.strftime(
                            "%Y-%m-%d %H:%M:%S", time.localtime(ts)
                        )
                writer.writerow(formatted)

        return filepath

    def _export_stats_csv(self, stats: Dict[str, Any], filepath: str) -> str:
        """Export statistics as CSV.

        Args:
            stats: Statistics dictionary.
            filepath: Output file path.

        Returns:
            Path to the exported file.
        """
        os.makedirs(os.path.dirname(filepath) if os.path.dirname(filepath) else ".", exist_ok=True)

        with open(filepath, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["metric", "value"])

            if isinstance(stats, dict):
                self._flatten_dict_to_csv(stats, writer)

        return filepath

    @staticmethod
    def _flatten_dict_to_csv(
        data: Dict[str, Any],
        writer: Any,
        prefix: str = "",
    ) -> None:
        """Recursively flatten a dictionary and write to CSV.

        Args:
            data: Dictionary to flatten.
            writer: CSV writer instance.
            prefix: Key prefix for nested values.
        """
        for key, value in data.items():
            full_key = f"{prefix}.{key}" if prefix else key
            if isinstance(value, dict):
                DataExporter._flatten_dict_to_csv(value, writer, full_key)
            elif isinstance(value, list):
                writer.writerow([full_key, json.dumps(value, ensure_ascii=False)])
            else:
                writer.writerow([full_key, value])

    def get_export_list(self) -> List[str]:
        """List all files in the output directory.

        Returns:
            List of filenames in the output directory.
        """
        if not os.path.exists(self.output_dir):
            return []
        return [
            f for f in os.listdir(self.output_dir)
            if os.path.isfile(os.path.join(self.output_dir, f))
        ]

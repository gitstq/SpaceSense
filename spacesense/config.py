"""
Configuration management module for SpaceSense.

Supports loading configuration from JSON files, YAML-like formats,
and provides sensible defaults for all parameters.
"""

import json
import os
from typing import Any, Dict, List, Optional, Union


# Default configuration constants
DEFAULT_CONFIG: Dict[str, Any] = {
    "signal": {
        "window_size": 10,
        "smoothing_factor": 0.3,
        "outlier_threshold": 3.0,
        "normalization_range": (-100, -20),
        "sample_rate_hz": 1.0,
        "max_buffer_size": 1000,
    },
    "presence": {
        "variance_threshold": 2.0,
        "min_samples": 5,
        "confidence_threshold": 0.7,
        "adaptation_rate": 0.01,
        "cooldown_seconds": 5,
    },
    "activity": {
        "pattern_window": 20,
        "classification_window": 30,
        "min_confidence": 0.6,
        "activity_types": [
            "still", "walking", "running", "sitting",
            "falling", "approaching", "leaving",
        ],
    },
    "zones": {
        "max_zones": 8,
        "transition_timeout": 30,
        "dwell_time_window": 60,
    },
    "alerts": {
        "enabled": True,
        "levels": ["info", "warning", "critical"],
        "max_history": 100,
        "console_output": True,
        "file_logging": False,
        "log_file": "spacesense_alerts.log",
    },
    "export": {
        "default_format": "csv",
        "output_dir": "./exports",
        "include_timestamps": True,
        "compress": False,
    },
    "tui": {
        "refresh_rate_ms": 500,
        "waveform_width": 60,
        "waveform_height": 10,
        "color_enabled": True,
        "heatmap_size": 8,
    },
}


class Config:
    """Manages SpaceSense configuration with validation and defaults.

    Loads configuration from JSON files and merges with default values.
    Validates all configuration parameters and provides typed access.

    Attributes:
        data: The full configuration dictionary.
        signal: Signal processing configuration.
        presence: Presence detection configuration.
        activity: Activity recognition configuration.
        zones: Zone monitoring configuration.
        alerts: Alert management configuration.
        export: Data export configuration.
        tui: TUI display configuration.

    Example::

        >>> cfg = Config()
        >>> cfg.load_file("my_config.json")
        >>> print(cfg.signal["window_size"])
        10
    """

    def __init__(self, config_dict: Optional[Dict[str, Any]] = None) -> None:
        """Initialize Config with optional user-provided dictionary.

        Args:
            config_dict: Optional configuration dictionary to merge with defaults.
        """
        self.data: Dict[str, Any] = self._deep_copy(DEFAULT_CONFIG)
        if config_dict:
            self._merge(self.data, config_dict)
        self._validate()

    @property
    def signal(self) -> Dict[str, Any]:
        """Access signal processing configuration."""
        return self.data["signal"]

    @property
    def presence(self) -> Dict[str, Any]:
        """Access presence detection configuration."""
        return self.data["presence"]

    @property
    def activity(self) -> Dict[str, Any]:
        """Access activity recognition configuration."""
        return self.data["activity"]

    @property
    def zones(self) -> Dict[str, Any]:
        """Access zone monitoring configuration."""
        return self.data["zones"]

    @property
    def alerts(self) -> Dict[str, Any]:
        """Access alert management configuration."""
        return self.data["alerts"]

    @property
    def export(self) -> Dict[str, Any]:
        """Access data export configuration."""
        return self.data["export"]

    @property
    def tui(self) -> Dict[str, Any]:
        """Access TUI display configuration."""
        return self.data["tui"]

    def load_file(self, filepath: str) -> None:
        """Load configuration from a JSON file.

        Args:
            filepath: Path to the JSON configuration file.

        Raises:
            FileNotFoundError: If the configuration file does not exist.
            json.JSONDecodeError: If the file contains invalid JSON.
            ValueError: If the configuration is invalid.
        """
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Configuration file not found: {filepath}")

        with open(filepath, "r", encoding="utf-8") as f:
            user_config = json.load(f)

        self._merge(self.data, user_config)
        self._validate()

    def load_yaml(self, filepath: str) -> None:
        """Load configuration from a YAML-like file (simple key-value format).

        Supports a simplified YAML format using only basic mappings and lists.
        For full YAML support, use JSON format instead.

        Args:
            filepath: Path to the YAML configuration file.

        Raises:
            FileNotFoundError: If the configuration file does not exist.
            ValueError: If the configuration is invalid.
        """
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Configuration file not found: {filepath}")

        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()

        # Simple YAML parser for basic key-value pairs
        user_config = self._parse_simple_yaml(content)
        self._merge(self.data, user_config)
        self._validate()

    def save(self, filepath: str) -> None:
        """Save current configuration to a JSON file.

        Args:
            filepath: Path where the configuration will be saved.
        """
        os.makedirs(os.path.dirname(filepath) if os.path.dirname(filepath) else ".", exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2, ensure_ascii=False)

    def get(self, key_path: str, default: Any = None) -> Any:
        """Get a configuration value using dot-notation path.

        Args:
            key_path: Dot-separated path to the configuration value
                      (e.g., "signal.window_size").
            default: Default value if the key is not found.

        Returns:
            The configuration value, or default if not found.
        """
        keys = key_path.split(".")
        value: Any = self.data
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        return value

    def set(self, key_path: str, value: Any) -> None:
        """Set a configuration value using dot-notation path.

        Args:
            key_path: Dot-separated path to the configuration value
                      (e.g., "signal.window_size").
            value: The value to set.
        """
        keys = key_path.split(".")
        config = self.data
        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]
        config[keys[-1]] = value

    def to_dict(self) -> Dict[str, Any]:
        """Return a deep copy of the full configuration dictionary.

        Returns:
            A deep copy of the configuration data.
        """
        return self._deep_copy(self.data)

    def _validate(self) -> None:
        """Validate all configuration parameters.

        Raises:
            ValueError: If any configuration parameter is invalid.
        """
        # Validate signal config
        sig = self.data["signal"]
        if not (1 <= sig["window_size"] <= 100):
            raise ValueError("signal.window_size must be between 1 and 100")
        if not (0.0 < sig["smoothing_factor"] <= 1.0):
            raise ValueError("signal.smoothing_factor must be between 0.0 (exclusive) and 1.0")
        if sig["outlier_threshold"] <= 0:
            raise ValueError("signal.outlier_threshold must be positive")
        if sig["normalization_range"][0] >= sig["normalization_range"][1]:
            raise ValueError("signal.normalization_range must be (min, max) with min < max")
        if sig["sample_rate_hz"] <= 0:
            raise ValueError("signal.sample_rate_hz must be positive")

        # Validate presence config
        pres = self.data["presence"]
        if pres["variance_threshold"] < 0:
            raise ValueError("presence.variance_threshold must be non-negative")
        if not (0 < pres["confidence_threshold"] <= 1.0):
            raise ValueError("presence.confidence_threshold must be between 0 (exclusive) and 1.0")
        if not (0 < pres["adaptation_rate"] <= 1.0):
            raise ValueError("presence.adaptation_rate must be between 0 (exclusive) and 1.0")

        # Validate activity config
        act = self.data["activity"]
        if act["pattern_window"] < 2:
            raise ValueError("activity.pattern_window must be at least 2")
        if not (0 < act["min_confidence"] <= 1.0):
            raise ValueError("activity.min_confidence must be between 0 (exclusive) and 1.0")

        # Validate zones config
        zones = self.data["zones"]
        if zones["max_zones"] < 1:
            raise ValueError("zones.max_zones must be at least 1")

        # Validate alerts config
        alerts = self.data["alerts"]
        valid_levels = {"info", "warning", "critical"}
        for level in alerts["levels"]:
            if level not in valid_levels:
                raise ValueError(f"Invalid alert level: {level}. Must be one of {valid_levels}")

        # Validate export config
        exp = self.data["export"]
        if exp["default_format"] not in ("csv", "json"):
            raise ValueError('export.default_format must be "csv" or "json"')

        # Validate TUI config
        tui = self.data["tui"]
        if tui["refresh_rate_ms"] < 100:
            raise ValueError("tui.refresh_rate_ms must be at least 100")

    @staticmethod
    def _deep_copy(obj: Any) -> Any:
        """Create a deep copy of an object without using copy module tricks.

        Args:
            obj: The object to deep copy.

        Returns:
            A deep copy of the object.
        """
        if isinstance(obj, dict):
            return {k: Config._deep_copy(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [Config._deep_copy(item) for item in obj]
        return obj

    @staticmethod
    def _merge(base: Dict[str, Any], override: Dict[str, Any]) -> None:
        """Recursively merge override dict into base dict.

        Args:
            base: The base dictionary to merge into (modified in place).
            override: The override dictionary with values to merge.
        """
        for key, value in override.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                Config._merge(base[key], value)
            else:
                base[key] = Config._deep_copy(value)

    @staticmethod
    def _parse_simple_yaml(content: str) -> Dict[str, Any]:
        """Parse a simplified YAML format into a dictionary.

        Supports basic key-value pairs, nested mappings via indentation,
        and simple lists.

        Args:
            content: The YAML content string.

        Returns:
            Parsed configuration dictionary.
        """
        result: Dict[str, Any] = {}
        stack: List[Dict[str, Any]] = [result]
        indent_stack: List[int] = [-1]

        for line in content.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue

            indent = len(line) - len(line.lstrip())

            # Pop stack to find correct parent level
            while indent <= indent_stack[-1]:
                stack.pop()
                indent_stack.pop()

            if ":" in stripped:
                key, _, value = stripped.partition(":")
                key = key.strip()
                value = value.strip()

                if value == "":
                    # Nested mapping
                    new_dict: Dict[str, Any] = {}
                    stack[-1][key] = new_dict
                    stack.append(new_dict)
                    indent_stack.append(indent)
                elif value.startswith("[") and value.endswith("]"):
                    # List value
                    items = [item.strip().strip("'\"") for item in value[1:-1].split(",")]
                    stack[-1][key] = [item for item in items if item]
                elif value.lower() in ("true", "false"):
                    stack[-1][key] = value.lower() == "true"
                elif value.isdigit():
                    stack[-1][key] = int(value)
                elif value.replace(".", "", 1).isdigit():
                    stack[-1][key] = float(value)
                else:
                    stack[-1][key] = value.strip("'\"")

        return result

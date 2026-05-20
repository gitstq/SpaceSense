"""
SpaceSense - Lightweight WiFi Spatial Intelligence Sensing Engine.

Detects human presence, recognizes activities, and provides spatial awareness
through WiFi RSSI signal analysis. No cameras required - privacy preserving.

This package uses only Python standard library (3.8+) with zero external dependencies.
"""

__version__ = "1.0.0"
__author__ = "SpaceSense Team"
__license__ = "MIT"

from spacesense.core import SignalProcessor, PresenceDetector, ActivityRecognizer, ZoneMonitor
from spacesense.analyzer import SignalAnalyzer, PatternMatcher, TrendDetector
from spacesense.alert import AlertManager
from spacesense.export import DataExporter
from spacesense.config import Config

__all__ = [
    "SignalProcessor",
    "PresenceDetector",
    "ActivityRecognizer",
    "ZoneMonitor",
    "SignalAnalyzer",
    "PatternMatcher",
    "TrendDetector",
    "AlertManager",
    "DataExporter",
    "Config",
]

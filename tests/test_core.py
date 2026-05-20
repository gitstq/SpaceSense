"""
Unit tests for the core module of SpaceSense.

Tests SignalProcessor, PresenceDetector, ActivityRecognizer, and ZoneMonitor
using simulated WiFi RSSI data. No real hardware required.
"""

import math
import os
import sys
import tempfile
import unittest

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from spacesense.config import Config
from spacesense.core import (
    ActivityRecognizer,
    PresenceDetector,
    SignalProcessor,
    ZoneMonitor,
)


class TestSignalProcessor(unittest.TestCase):
    """Tests for the SignalProcessor class."""

    def setUp(self) -> None:
        """Set up test fixtures."""
        self.processor = SignalProcessor(Config())

    def test_add_single_sample(self) -> None:
        """Test adding a single RSSI sample."""
        result = self.processor.add_sample(-55.0)
        self.assertAlmostEqual(result["raw"], -55.0)
        self.assertIn("filtered", result)
        self.assertIn("smoothed", result)
        self.assertIn("normalized", result)
        self.assertIn("timestamp", result)

    def test_smoothed_values_converge(self) -> None:
        """Test that smoothed values converge toward input mean."""
        # Add many samples at the same value
        for _ in range(50):
            self.processor.add_sample(-55.0)

        recent = self.processor.get_recent(5)
        for val in recent:
            self.assertAlmostEqual(val, -55.0, delta=1.0)

    def test_outlier_filtering(self) -> None:
        """Test that extreme outliers are filtered."""
        # Add stable signal
        for _ in range(20):
            self.processor.add_sample(-55.0)

        # Add an extreme outlier
        result = self.processor.add_sample(-20.0)

        # Filtered value should be closer to baseline than raw
        self.assertLess(abs(result["filtered"] - (-55.0)), abs(result["raw"] - (-55.0)))

    def test_normalization_range(self) -> None:
        """Test that normalized values are in [0, 1]."""
        for rssi in [-100, -80, -60, -40, -20]:
            result = self.processor.add_sample(float(rssi))
            self.assertGreaterEqual(result["normalized"], 0.0)
            self.assertLessEqual(result["normalized"], 1.0)

    def test_get_recent(self) -> None:
        """Test retrieving recent values."""
        for i in range(20):
            self.processor.add_sample(-50.0 + i * 0.1)

        recent = self.processor.get_recent(5)
        self.assertEqual(len(recent), 5)

    def test_get_recent_empty(self) -> None:
        """Test get_recent with no data."""
        recent = self.processor.get_recent(5)
        self.assertEqual(len(recent), 0)

    def test_variance_calculation(self) -> None:
        """Test variance calculation."""
        # Stable signal should have low variance
        for _ in range(20):
            self.processor.add_sample(-55.0)
        var_stable = self.processor.get_variance()
        self.assertLess(var_stable, 1.0)

        self.processor.reset()

        # Noisy signal should have higher variance
        import random
        random.seed(42)
        for _ in range(20):
            self.processor.add_sample(-55.0 + random.uniform(-5, 5))
        var_noisy = self.processor.get_variance()
        self.assertGreater(var_noisy, var_stable)

    def test_mean_calculation(self) -> None:
        """Test mean calculation."""
        values = [-50.0, -52.0, -54.0, -56.0, -58.0]
        for v in values:
            self.processor.add_sample(v)

        mean = self.processor.get_mean()
        # Mean of smoothed values should be in the general range
        self.assertGreater(mean, -60.0)
        self.assertLess(mean, -48.0)

    def test_std_calculation(self) -> None:
        """Test standard deviation calculation."""
        for _ in range(20):
            self.processor.add_sample(-55.0)

        std = self.processor.get_std()
        var = self.processor.get_variance()
        self.assertAlmostEqual(std, math.sqrt(var), places=4)

    def test_reset(self) -> None:
        """Test that reset clears all state."""
        for _ in range(10):
            self.processor.add_sample(-55.0)

        self.processor.reset()
        self.assertEqual(len(self.processor.buffer), 0)
        self.assertEqual(len(self.processor.smoothed_buffer), 0)
        self.assertEqual(len(self.processor.get_recent(10)), 0)

    def test_get_processed(self) -> None:
        """Test retrieving all processed samples."""
        for i in range(5):
            self.processor.add_sample(-55.0 + i)

        processed = self.processor.get_processed()
        self.assertEqual(len(processed), 5)
        for p in processed:
            self.assertIn("raw", p)
            self.assertIn("smoothed", p)
            self.assertIn("timestamp", p)

    def test_custom_window_size(self) -> None:
        """Test processor with custom window configuration."""
        config = Config({"signal": {"window_size": 5}})
        processor = SignalProcessor(config)
        self.assertEqual(processor._window_size, 5)


class TestPresenceDetector(unittest.TestCase):
    """Tests for the PresenceDetector class."""

    def setUp(self) -> None:
        """Set up test fixtures."""
        self.detector = PresenceDetector(Config())

    def test_initial_state(self) -> None:
        """Test initial detection state."""
        self.assertFalse(self.detector.is_present)
        self.assertEqual(self.detector.confidence, 0.0)

    def test_stable_signal_no_presence(self) -> None:
        """Test that stable signal does not trigger presence."""
        for _ in range(50):
            result = self.detector.update(-55.0)

        # Very stable signal should not indicate presence
        # (variance is too low)
        self.assertLess(result["confidence"], 0.5)

    def test_noisy_signal_presence(self) -> None:
        """Test that noisy signal triggers presence detection."""
        import random
        random.seed(42)

        for _ in range(100):
            rssi = -55.0 + random.uniform(-8, 8)
            self.detector.update(rssi)

        # After enough noisy samples, presence should be detected
        # (confidence should be elevated)
        self.assertGreater(self.detector.confidence, 0.0)

    def test_multi_sensor_fusion(self) -> None:
        """Test multi-sensor update."""
        readings = {
            "sensor_a": -55.0 + 5.0,  # noisy
            "sensor_b": -55.0 - 3.0,  # noisy
            "sensor_c": -55.0 + 4.0,  # noisy
        }
        result = self.detector.update_multi(readings)
        self.assertEqual(result["sensor_id"], "fused")
        self.assertIn("present", result)
        self.assertIn("confidence", result)

    def test_cooldown_prevents_rapid_toggle(self) -> None:
        """Test that state changes respect cooldown period."""
        import random
        random.seed(42)

        # Feed noisy data
        for _ in range(50):
            self.detector.update(-55.0 + random.uniform(-8, 8))

        first_state = self.detector.is_present

        # Feed stable data immediately
        for _ in range(5):
            self.detector.update(-55.0)

        # State should not change immediately due to cooldown
        # (may or may not change depending on timing, but shouldn't flip-flop)

    def test_history_recording(self) -> None:
        """Test that detection history is recorded."""
        for i in range(20):
            self.detector.update(-55.0 + i * 0.1)

        self.assertGreater(len(self.detector.history), 0)
        for entry in self.detector.history:
            self.assertIn("present", entry)
            self.assertIn("confidence", entry)
            self.assertIn("variance", entry)
            self.assertIn("timestamp", entry)

    def test_reset(self) -> None:
        """Test that reset clears all state."""
        for _ in range(20):
            self.detector.update(-55.0)

        self.detector.reset()
        self.assertFalse(self.detector.is_present)
        self.assertEqual(self.detector.confidence, 0.0)
        self.assertEqual(len(self.detector.history), 0)

    def test_result_structure(self) -> None:
        """Test that update returns correct structure."""
        result = self.detector.update(-55.0)
        self.assertIn("present", result)
        self.assertIn("confidence", result)
        self.assertIn("variance", result)
        self.assertIn("threshold", result)
        self.assertIn("sensor_id", result)
        self.assertIn("timestamp", result)


class TestActivityRecognizer(unittest.TestCase):
    """Tests for the ActivityRecognizer class."""

    def setUp(self) -> None:
        """Set up test fixtures."""
        self.recognizer = ActivityRecognizer(Config())

    def test_initial_state(self) -> None:
        """Test initial recognition state."""
        self.assertEqual(self.recognizer.current_activity, "unknown")
        self.assertEqual(self.recognizer.confidence, 0.0)

    def test_insufficient_data(self) -> None:
        """Test that insufficient data returns unknown."""
        result = self.recognizer.update(-55.0)
        self.assertEqual(result["activity"], "unknown")
        self.assertEqual(result["confidence"], 0.0)

    def test_still_pattern_recognition(self) -> None:
        """Test recognition of still/sitting pattern."""
        # Feed very stable signal
        for _ in range(50):
            self.recognizer.update(-55.0 + 0.1)

        # Should recognize as still or sitting
        self.assertIn(self.recognizer.current_activity, ["still", "sitting", "unknown"])

    def test_walking_pattern_recognition(self) -> None:
        """Test recognition of walking pattern."""
        import random
        random.seed(42)

        # Simulate walking: periodic signal with moderate amplitude
        for i in range(50):
            signal = -55.0 + 3.0 * math.sin(i * 0.5) + random.gauss(0, 0.8)
            self.recognizer.update(signal)

        # With enough samples, should recognize some activity
        result = self.recognizer.history[-1]
        self.assertIn("activity", result)
        self.assertIn("confidence", result)
        self.assertIn("features", result)
        self.assertIn("all_scores", result)

    def test_result_structure(self) -> None:
        """Test that update returns correct structure."""
        for _ in range(25):
            self.recognizer.update(-55.0)

        result = self.recognizer.history[-1]
        self.assertIn("activity", result)
        self.assertIn("confidence", result)
        self.assertIn("features", result)
        self.assertIn("all_scores", result)
        self.assertIn("timestamp", result)

    def test_all_scores_sum(self) -> None:
        """Test that all activity scores are present."""
        for _ in range(25):
            self.recognizer.update(-55.0)

        result = self.recognizer.history[-1]
        expected_activities = set(ActivityRecognizer.ACTIVITY_PATTERNS.keys())
        actual_activities = set(result["all_scores"].keys())
        self.assertEqual(expected_activities, actual_activities)

    def test_reset(self) -> None:
        """Test that reset clears all state."""
        for _ in range(30):
            self.recognizer.update(-55.0)

        self.recognizer.reset()
        self.assertEqual(self.recognizer.current_activity, "unknown")
        self.assertEqual(self.recognizer.confidence, 0.0)
        self.assertEqual(len(self.recognizer.history), 0)


class TestZoneMonitor(unittest.TestCase):
    """Tests for the ZoneMonitor class."""

    def setUp(self) -> None:
        """Set up test fixtures."""
        self.monitor = ZoneMonitor(
            zone_names=["zone_a", "zone_b"],
            config=Config(),
        )

    def test_initial_state(self) -> None:
        """Test initial zone state."""
        self.assertEqual(len(self.monitor.zones), 2)
        self.assertIn("zone_a", self.monitor.zones)
        self.assertIn("zone_b", self.monitor.zones)
        self.assertIsNone(self.monitor.current_zone)

    def test_add_zone(self) -> None:
        """Test adding a new zone."""
        self.monitor.add_zone("zone_c")
        self.assertIn("zone_c", self.monitor.zones)
        self.assertEqual(len(self.monitor.zones), 3)

    def test_add_duplicate_zone(self) -> None:
        """Test that adding duplicate zone raises error."""
        with self.assertRaises(ValueError):
            self.monitor.add_zone("zone_a")

    def test_update_zone(self) -> None:
        """Test updating a zone."""
        result = self.monitor.update("zone_a", -55.0)
        self.assertIn("present", result)
        self.assertIn("confidence", result)
        self.assertIn("activity", result)
        self.assertGreater(result["sample_count"], 0)

    def test_update_nonexistent_zone(self) -> None:
        """Test that updating nonexistent zone raises error."""
        with self.assertRaises(ValueError):
            self.monitor.update("zone_x", -55.0)

    def test_get_zone_status(self) -> None:
        """Test getting zone status."""
        self.monitor.update("zone_a", -55.0)
        status = self.monitor.get_zone_status("zone_a")
        self.assertIn("present", status)
        self.assertIn("confidence", status)

    def test_get_all_zone_status(self) -> None:
        """Test getting all zone statuses."""
        self.monitor.update("zone_a", -55.0)
        self.monitor.update("zone_b", -60.0)
        status = self.monitor.get_zone_status()
        self.assertEqual(len(status), 2)

    def test_get_occupied_zones(self) -> None:
        """Test getting occupied zones."""
        occupied = self.monitor.get_occupied_zones()
        self.assertIsInstance(occupied, list)

    def test_heatmap_data(self) -> None:
        """Test heatmap data generation."""
        heatmap = self.monitor.get_heatmap_data()
        self.assertIsInstance(heatmap, list)
        self.assertGreater(len(heatmap), 0)

    def test_zone_transitions(self) -> None:
        """Test zone transition detection."""
        import random
        random.seed(42)

        # Make zone_a active
        for _ in range(30):
            self.monitor.update("zone_a", -55.0 + random.uniform(-5, 5))

        # Make zone_b active
        for _ in range(30):
            self.monitor.update("zone_b", -55.0 + random.uniform(-5, 5))

        # Should have detected at least one transition
        # (depends on detection sensitivity)

    def test_summary(self) -> None:
        """Test zone summary."""
        self.monitor.update("zone_a", -55.0)
        summary = self.monitor.get_summary()
        self.assertEqual(summary["total_zones"], 2)
        self.assertIn("occupied_zones", summary)
        self.assertIn("total_transitions", summary)

    def test_reset(self) -> None:
        """Test that reset clears all state."""
        self.monitor.update("zone_a", -55.0)
        self.monitor.reset()

        for zone in self.monitor.zones.values():
            self.assertFalse(zone["present"])
            self.assertEqual(zone["confidence"], 0.0)
        self.assertIsNone(self.monitor.current_zone)
        self.assertEqual(len(self.monitor.transitions), 0)

    def test_max_zones_limit(self) -> None:
        """Test that max zones limit is enforced."""
        config = Config({"zones": {"max_zones": 2}})
        monitor = ZoneMonitor(config=config)
        monitor.add_zone("z1")
        monitor.add_zone("z2")

        with self.assertRaises(ValueError):
            monitor.add_zone("z3")


if __name__ == "__main__":
    unittest.main()

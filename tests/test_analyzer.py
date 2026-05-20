"""
Unit tests for the analyzer module of SpaceSense.

Tests SignalAnalyzer, PatternMatcher, and TrendDetector.
"""

import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from spacesense.analyzer import PatternMatcher, SignalAnalyzer, TrendDetector


class TestSignalAnalyzer(unittest.TestCase):
    """Tests for the SignalAnalyzer class."""

    def setUp(self) -> None:
        """Set up test fixtures."""
        self.analyzer = SignalAnalyzer()
        self.test_data = [-55.0, -56.0, -54.0, -57.0, -55.0,
                          -56.0, -54.0, -55.0, -57.0, -54.0,
                          -55.0, -56.0, -53.0, -57.0, -55.0,
                          -56.0, -54.0, -55.0, -56.0, -55.0]

    def test_analyze_basic(self) -> None:
        """Test basic statistical analysis."""
        stats = self.analyzer.analyze(self.test_data)

        self.assertEqual(stats["count"], 20.0)
        self.assertGreater(stats["mean"], -60.0)
        self.assertLess(stats["mean"], -50.0)
        self.assertGreater(stats["std"], 0.0)
        self.assertGreater(stats["variance"], 0.0)
        self.assertGreater(stats["min"], -100.0)
        self.assertLess(stats["max"], -20.0)
        self.assertGreater(stats["range"], 0.0)

    def test_analyze_empty(self) -> None:
        """Test analysis with empty data."""
        stats = self.analyzer.analyze([])
        self.assertEqual(stats["count"], 0.0)
        self.assertEqual(stats["mean"], 0.0)

    def test_analyze_single_value(self) -> None:
        """Test analysis with single value."""
        stats = self.analyzer.analyze([-55.0])
        self.assertEqual(stats["count"], 1.0)
        self.assertAlmostEqual(stats["mean"], -55.0)
        self.assertEqual(stats["std"], 0.0)

    def test_analyze_constant(self) -> None:
        """Test analysis with constant values."""
        stats = self.analyzer.analyze([-55.0] * 10)
        self.assertAlmostEqual(stats["mean"], -55.0)
        self.assertAlmostEqual(stats["variance"], 0.0, places=4)
        self.assertAlmostEqual(stats["std"], 0.0, places=4)

    def test_median_calculation(self) -> None:
        """Test median calculation."""
        # Odd number of elements
        stats = self.analyzer.analyze([1.0, 2.0, 3.0, 4.0, 5.0])
        self.assertAlmostEqual(stats["median"], 3.0)

        # Even number of elements
        stats = self.analyzer.analyze([1.0, 2.0, 3.0, 4.0])
        self.assertAlmostEqual(stats["median"], 2.5)

    def test_range_calculation(self) -> None:
        """Test peak-to-peak range calculation."""
        stats = self.analyzer.analyze([-60.0, -50.0, -55.0])
        self.assertAlmostEqual(stats["range"], 10.0)

    def test_rms_calculation(self) -> None:
        """Test RMS calculation."""
        # RMS of [3, 4] = sqrt((9+16)/2) = sqrt(12.5) ~ 3.5355
        stats = self.analyzer.analyze([3.0, 4.0])
        self.assertAlmostEqual(stats["rms"], 3.5355, places=3)

    def test_snr_calculation(self) -> None:
        """Test SNR calculation."""
        stats = self.analyzer.analyze(self.test_data)
        self.assertIsInstance(stats["snr_db"], float)

    def test_windowed_analysis(self) -> None:
        """Test sliding window analysis."""
        results = self.analyzer.analyze_windowed(self.test_data, window_size=5)
        # 20 samples with window 5 = 16 windows
        self.assertEqual(len(results), 16)

        for stats in results:
            self.assertIn("mean", stats)
            self.assertIn("variance", stats)

    def test_windowed_analysis_short_data(self) -> None:
        """Test windowed analysis with data shorter than window."""
        results = self.analyzer.analyze_windowed([1.0, 2.0], window_size=5)
        self.assertEqual(len(results), 1)

    def test_spectral_features(self) -> None:
        """Test spectral feature extraction."""
        features = self.analyzer.compute_spectral_features(self.test_data)
        self.assertIn("dominant_freq", features)
        self.assertIn("spectral_energy", features)
        self.assertIn("spectral_centroid", features)
        self.assertIn("bandwidth", features)
        self.assertGreaterEqual(features["dominant_freq"], 0.0)
        self.assertLessEqual(features["dominant_freq"], 1.0)

    def test_spectral_features_short_data(self) -> None:
        """Test spectral features with insufficient data."""
        features = self.analyzer.compute_spectral_features([1.0, 2.0])
        self.assertEqual(features["dominant_freq"], 0.0)

    def test_spectral_features_sine_wave(self) -> None:
        """Test spectral features on a known sine wave."""
        # Create a sine wave with known frequency
        sine_data = [math.sin(2 * math.pi * i / 10) for i in range(100)]
        features = self.analyzer.compute_spectral_features(sine_data)
        # Should detect a dominant frequency
        self.assertGreater(features["spectral_energy"], 0.0)

    def test_add_and_set_data(self) -> None:
        """Test add_data and set_data methods."""
        self.analyzer.add_data([-55.0, -56.0])
        self.analyzer.add_data([-54.0])
        stats = self.analyzer.analyze()
        self.assertEqual(stats["count"], 3.0)

        self.analyzer.set_data([-50.0, -51.0])
        stats = self.analyzer.analyze()
        self.assertEqual(stats["count"], 2.0)

    def test_clear(self) -> None:
        """Test clearing stored data."""
        self.analyzer.add_data(self.test_data)
        self.analyzer.clear()
        stats = self.analyzer.analyze()
        self.assertEqual(stats["count"], 0.0)


class TestPatternMatcher(unittest.TestCase):
    """Tests for the PatternMatcher class."""

    def setUp(self) -> None:
        """Set up test fixtures."""
        self.matcher = PatternMatcher()

    def test_builtin_patterns_loaded(self) -> None:
        """Test that built-in patterns are loaded."""
        patterns = self.matcher.list_patterns()
        self.assertIn("still", patterns)
        self.assertIn("walking", patterns)
        self.assertIn("running", patterns)

    def test_add_custom_pattern(self) -> None:
        """Test adding a custom pattern."""
        self.matcher.add_pattern("custom", [1.0, 2.0, 3.0])
        self.assertIn("custom", self.matcher.list_patterns())

    def test_remove_pattern(self) -> None:
        """Test removing a pattern."""
        self.matcher.add_pattern("temp", [1.0, 2.0])
        self.assertTrue(self.matcher.remove_pattern("temp"))
        self.assertNotIn("temp", self.matcher.list_patterns())

    def test_remove_nonexistent_pattern(self) -> None:
        """Test removing a nonexistent pattern."""
        self.assertFalse(self.matcher.remove_pattern("nonexistent"))

    def test_match_dtw(self) -> None:
        """Test DTW pattern matching."""
        # Create data similar to the walking pattern
        walking_data = [
            -55.0, -53.0, -57.0, -52.0, -58.0, -51.0, -57.0, -53.0,
            -56.0, -54.0, -57.0, -52.0, -58.0, -51.0, -57.0, -53.0,
            -56.0, -54.0, -57.0, -53.0,
        ]
        result = self.matcher.match(walking_data, method="dtw")
        self.assertEqual(result["method"], "dtw")
        self.assertIn("best_match", result)
        self.assertIn("score", result)
        self.assertIn("all_scores", result)
        self.assertGreaterEqual(result["score"], 0.0)
        self.assertLessEqual(result["score"], 1.0)

    def test_match_correlation(self) -> None:
        """Test correlation pattern matching."""
        still_data = [-55.0] * 20
        result = self.matcher.match(still_data, method="correlation")
        self.assertEqual(result["method"], "correlation")
        self.assertIn("best_match", result)

    def test_match_empty_data(self) -> None:
        """Test matching with empty data."""
        result = self.matcher.match([])
        self.assertEqual(result["best_match"], "none")
        self.assertEqual(result["score"], 0.0)

    def test_match_no_patterns(self) -> None:
        """Test matching with no patterns."""
        empty_matcher = PatternMatcher()
        for name in empty_matcher.list_patterns():
            empty_matcher.remove_pattern(name)
        result = empty_matcher.match([-55.0] * 20)
        self.assertEqual(result["best_match"], "none")

    def test_dtw_identical_sequences(self) -> None:
        """Test DTW distance of identical sequences."""
        seq = [1.0, 2.0, 3.0, 4.0, 5.0]
        dist = PatternMatcher._dtw_distance(seq, seq)
        self.assertAlmostEqual(dist, 0.0, places=4)

    def test_dtw_different_sequences(self) -> None:
        """Test DTW distance of different sequences."""
        seq_a = [1.0, 2.0, 3.0]
        seq_b = [10.0, 20.0, 30.0]
        dist = PatternMatcher._dtw_distance(seq_a, seq_b)
        self.assertGreater(dist, 0.0)

    def test_dtw_empty_sequence(self) -> None:
        """Test DTW distance with empty sequence."""
        dist = PatternMatcher._dtw_distance([], [1.0, 2.0])
        self.assertEqual(dist, float("inf"))

    def test_correlation_perfect(self) -> None:
        """Test correlation of identical sequences."""
        seq = [1.0, 2.0, 3.0, 4.0, 5.0]
        corr = PatternMatcher._normalized_correlation(seq, seq)
        self.assertAlmostEqual(corr, 1.0, places=4)

    def test_correlation_opposite(self) -> None:
        """Test correlation of opposite sequences."""
        seq_a = [1.0, 2.0, 3.0, 4.0, 5.0]
        seq_b = [5.0, 4.0, 3.0, 2.0, 1.0]
        corr = PatternMatcher._normalized_correlation(seq_a, seq_b)
        # Opposite sequences should have low correlation
        self.assertLess(corr, 0.5)

    def test_correlation_short_sequences(self) -> None:
        """Test correlation with short sequences."""
        corr = PatternMatcher._normalized_correlation([1.0], [2.0])
        self.assertEqual(corr, 0.0)

    def test_correlation_different_lengths(self) -> None:
        """Test correlation with different length sequences."""
        corr = PatternMatcher._normalized_correlation([1.0, 2.0], [1.0, 2.0, 3.0])
        self.assertEqual(corr, 0.0)


class TestTrendDetector(unittest.TestCase):
    """Tests for the TrendDetector class."""

    def setUp(self) -> None:
        """Set up test fixtures."""
        self.detector = TrendDetector(sensitivity=1.0)

    def test_detect_rising_trend(self) -> None:
        """Test detection of rising trend."""
        rising_data = [float(i) for i in range(50)]
        self.detector.set_data(rising_data)
        trend = self.detector.detect_trend()
        self.assertEqual(trend["direction"], "rising")
        self.assertGreater(trend["slope"], 0)

    def test_detect_falling_trend(self) -> None:
        """Test detection of falling trend."""
        falling_data = [float(50 - i) for i in range(50)]
        self.detector.set_data(falling_data)
        trend = self.detector.detect_trend()
        self.assertEqual(trend["direction"], "falling")
        self.assertLess(trend["slope"], 0)

    def test_detect_stable_trend(self) -> None:
        """Test detection of stable trend."""
        stable_data = [-55.0 + 0.01 * (i % 2) for i in range(50)]
        self.detector.set_data(stable_data)
        trend = self.detector.detect_trend()
        self.assertEqual(trend["direction"], "stable")

    def test_trend_insufficient_data(self) -> None:
        """Test trend detection with insufficient data."""
        self.detector.set_data([1.0, 2.0])
        trend = self.detector.detect_trend()
        self.assertEqual(trend["direction"], "stable")

    def test_changepoint_detection(self) -> None:
        """Test changepoint detection."""
        # Create data with a clear changepoint
        data = [-55.0] * 30 + [-45.0] * 30
        self.detector.set_data(data)
        changepoints = self.detector.detect_changepoints()
        # Should detect the shift
        self.assertGreater(len(changepoints), 0)

    def test_changepoint_no_change(self) -> None:
        """Test changepoint detection with no changes."""
        data = [-55.0 + 0.01 * (i % 3) for i in range(100)]
        self.detector.set_data(data)
        changepoints = self.detector.detect_changepoints(threshold=5.0)
        # Should detect few or no changepoints
        self.assertLess(len(changepoints), 3)

    def test_changepoint_insufficient_data(self) -> None:
        """Test changepoint detection with insufficient data."""
        self.detector.set_data([1.0, 2.0, 3.0])
        changepoints = self.detector.detect_changepoints()
        self.assertEqual(len(changepoints), 0)

    def test_periodicity_detection(self) -> None:
        """Test periodicity detection."""
        # Create periodic data
        period = 10
        data = [math.sin(2 * math.pi * i / period) * 5 - 55 for i in range(100)]
        self.detector.set_data(data)
        result = self.detector.detect_periodicity(max_period=50)

        self.assertIn("is_periodic", result)
        self.assertIn("period", result)
        self.assertIn("confidence", result)

    def test_periodicity_insufficient_data(self) -> None:
        """Test periodicity detection with insufficient data."""
        self.detector.set_data([1.0, 2.0, 3.0])
        result = self.detector.detect_periodicity()
        self.assertFalse(result["is_periodic"])

    def test_anomaly_score(self) -> None:
        """Test anomaly score calculation."""
        # Set baseline
        self.detector.set_data([-55.0] * 50)

        # Normal value
        score_normal = self.detector.get_anomaly_score(-55.0)
        self.assertLess(score_normal, 0.5)

        # Anomalous value
        score_anomaly = self.detector.get_anomaly_score(-30.0)
        self.assertGreater(score_anomaly, score_normal)

    def test_anomaly_score_no_baseline(self) -> None:
        """Test anomaly score with no baseline."""
        score = self.detector.get_anomaly_score(-55.0)
        self.assertEqual(score, 0.0)

    def test_sensitivity_effect(self) -> None:
        """Test that sensitivity affects detection."""
        data = [-55.0] * 30 + [-45.0] * 30

        # Low sensitivity
        detector_low = TrendDetector(sensitivity=0.1)
        detector_low.set_data(data)
        cp_low = detector_low.detect_changepoints()

        # High sensitivity
        detector_high = TrendDetector(sensitivity=5.0)
        detector_high.set_data(data)
        cp_high = detector_high.detect_changepoints()

        # Higher sensitivity should detect more changepoints
        self.assertGreaterEqual(len(cp_high), len(cp_low))

    def test_add_data(self) -> None:
        """Test adding data incrementally."""
        self.detector.add_data([-55.0] * 10)
        self.detector.add_data([-54.0] * 10)
        trend = self.detector.detect_trend()
        self.assertIn("direction", trend)

    def test_clear(self) -> None:
        """Test clearing stored data."""
        self.detector.set_data([-55.0] * 50)
        self.detector.clear()
        trend = self.detector.detect_trend()
        self.assertEqual(trend["direction"], "stable")


if __name__ == "__main__":
    unittest.main()

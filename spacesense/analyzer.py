"""
Data analysis module for SpaceSense.

Provides signal analysis, pattern matching, and trend detection capabilities:
- SignalAnalyzer: Statistical analysis of WiFi signal data
- PatternMatcher: Activity pattern matching with DTW similarity
- TrendDetector: Signal trend analysis and anomaly detection
"""

import math
from typing import Any, Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Signal Analyzer
# ---------------------------------------------------------------------------

class SignalAnalyzer:
    """Statistical analysis of WiFi RSSI signal data.

    Computes comprehensive statistics including mean, variance, peak-to-peak,
    signal-to-noise ratio, and more for signal quality assessment.

    Example::

        >>> sa = SignalAnalyzer()
        >>> stats = sa.analyze([-55, -56, -54, -57, -55])
        >>> print(stats['mean'], stats['std'])
    """

    def __init__(self) -> None:
        """Initialize the SignalAnalyzer."""
        self._data: List[float] = []

    def add_data(self, values: List[float]) -> None:
        """Add data values for analysis.

        Args:
            values: List of RSSI values to add.
        """
        self._data.extend(values)

    def set_data(self, values: List[float]) -> None:
        """Replace all stored data with new values.

        Args:
            values: List of RSSI values.
        """
        self._data = list(values)

    def analyze(self, data: Optional[List[float]] = None) -> Dict[str, float]:
        """Perform comprehensive statistical analysis on the data.

        Args:
            data: Optional data to analyze. Uses stored data if None.

        Returns:
            Dictionary of statistical measures:
                - count: Number of samples
                - mean: Arithmetic mean
                - median: Median value
                - std: Standard deviation
                - variance: Variance
                - min: Minimum value
                - max: Maximum value
                - range: Peak-to-peak range
                - snr_db: Signal-to-noise ratio in dB
                - rms: Root mean square
                - skewness: Skewness of distribution
                - kurtosis: Kurtosis of distribution
        """
        values = data if data is not None else self._data
        if not values:
            return self._empty_stats()

        n = len(values)
        mean = sum(values) / n

        sorted_vals = sorted(values)
        if n % 2 == 0:
            median = (sorted_vals[n // 2 - 1] + sorted_vals[n // 2]) / 2
        else:
            median = sorted_vals[n // 2]

        variance = sum((x - mean) ** 2 for x in values) / n
        std = math.sqrt(variance) if variance > 0 else 0.0

        min_val = min(values)
        max_val = max(values)
        peak_to_peak = max_val - min_val

        # RMS
        rms = math.sqrt(sum(x ** 2 for x in values) / n)

        # SNR: ratio of mean signal power to noise power
        # Using mean as signal, std as noise
        signal_power = mean ** 2 if mean != 0 else 1e-10
        noise_power = variance if variance > 0 else 1e-10
        snr_db = 10 * math.log10(abs(signal_power) / noise_power)

        # Skewness
        if std > 0:
            skewness = sum((x - mean) ** 3 for x in values) / (n * std ** 3)
        else:
            skewness = 0.0

        # Kurtosis (excess kurtosis)
        if std > 0:
            kurtosis = sum((x - mean) ** 4 for x in values) / (n * std ** 4) - 3.0
        else:
            kurtosis = 0.0

        return {
            "count": float(n),
            "mean": round(mean, 4),
            "median": round(median, 4),
            "std": round(std, 4),
            "variance": round(variance, 4),
            "min": round(min_val, 4),
            "max": round(max_val, 4),
            "range": round(peak_to_peak, 4),
            "snr_db": round(snr_db, 4),
            "rms": round(rms, 4),
            "skewness": round(skewness, 4),
            "kurtosis": round(kurtosis, 4),
        }

    def analyze_windowed(
        self,
        data: Optional[List[float]] = None,
        window_size: int = 10,
    ) -> List[Dict[str, float]]:
        """Perform sliding window analysis on the data.

        Args:
            data: Optional data to analyze. Uses stored data if None.
            window_size: Size of the sliding window.

        Returns:
            List of statistical dictionaries, one per window position.
        """
        values = data if data is not None else self._data
        if len(values) < window_size:
            return [self.analyze(values)] if values else []

        results: List[Dict[str, float]] = []
        for i in range(len(values) - window_size + 1):
            window = values[i : i + window_size]
            results.append(self.analyze(window))
        return results

    def compute_spectral_features(self, data: Optional[List[float]] = None) -> Dict[str, float]:
        """Compute basic spectral features using DFT.

        Performs a simple Discrete Fourier Transform to extract frequency-domain
        features from the signal.

        Args:
            data: Optional data to analyze. Uses stored data if None.

        Returns:
            Dictionary of spectral features:
                - dominant_freq: Dominant frequency (normalized 0-1)
                - spectral_energy: Total spectral energy
                - spectral_centroid: Spectral centroid
                - bandwidth: Spectral bandwidth
        """
        values = data if data is not None else self._data
        if len(values) < 4:
            return {
                "dominant_freq": 0.0,
                "spectral_energy": 0.0,
                "spectral_centroid": 0.0,
                "bandwidth": 0.0,
            }

        n = len(values)

        # Simple DFT (only positive frequencies)
        magnitudes: List[float] = []
        for k in range(n // 2):
            real = sum(
                values[t] * math.cos(2 * math.pi * k * t / n)
                for t in range(n)
            )
            imag = sum(
                values[t] * math.sin(2 * math.pi * k * t / n)
                for t in range(n)
            )
            magnitudes.append(math.sqrt(real ** 2 + imag ** 2))

        if not magnitudes:
            return {
                "dominant_freq": 0.0,
                "spectral_energy": 0.0,
                "spectral_centroid": 0.0,
                "bandwidth": 0.0,
            }

        # Dominant frequency
        max_mag = max(magnitudes)
        dominant_idx = magnitudes.index(max_mag)
        dominant_freq = dominant_idx / n

        # Spectral energy
        spectral_energy = sum(m ** 2 for m in magnitudes)

        # Spectral centroid
        total_mag = sum(magnitudes)
        if total_mag > 0:
            spectral_centroid = sum(
                i * m for i, m in enumerate(magnitudes)
            ) / (total_mag * n)
        else:
            spectral_centroid = 0.0

        # Bandwidth
        if total_mag > 0:
            centroid_idx = spectral_centroid * n
            bandwidth = math.sqrt(
                sum(
                    m * ((i - centroid_idx) / n) ** 2
                    for i, m in enumerate(magnitudes)
                ) / total_mag
            )
        else:
            bandwidth = 0.0

        return {
            "dominant_freq": round(dominant_freq, 4),
            "spectral_energy": round(spectral_energy, 4),
            "spectral_centroid": round(spectral_centroid, 4),
            "bandwidth": round(bandwidth, 4),
        }

    @staticmethod
    def _empty_stats() -> Dict[str, float]:
        """Return an empty statistics dictionary.

        Returns:
            Dictionary with all zero/empty values.
        """
        return {
            "count": 0.0,
            "mean": 0.0,
            "median": 0.0,
            "std": 0.0,
            "variance": 0.0,
            "min": 0.0,
            "max": 0.0,
            "range": 0.0,
            "snr_db": 0.0,
            "rms": 0.0,
            "skewness": 0.0,
            "kurtosis": 0.0,
        }

    def clear(self) -> None:
        """Clear all stored data."""
        self._data.clear()


# ---------------------------------------------------------------------------
# Pattern Matcher
# ---------------------------------------------------------------------------

class PatternMatcher:
    """Activity pattern matching engine with DTW similarity scoring.

    Maintains a library of predefined activity patterns and matches input
    signal sequences against them using Dynamic Time Warping.

    Example::

        >>> pm = PatternMatcher()
        >>> pm.add_pattern("walking", walking_signal_data)
        >>> result = pm.match(test_signal)
        >>> print(result['best_match'], result['score'])
    """

    # Built-in activity patterns (synthetic signal templates)
    BUILTIN_PATTERNS: Dict[str, List[float]] = {
        "still": [
            -55.0, -55.1, -54.9, -55.0, -55.2, -54.8, -55.0, -55.1,
            -54.9, -55.0, -55.1, -54.9, -55.0, -55.2, -54.8, -55.0,
            -55.1, -54.9, -55.0, -55.0,
        ],
        "walking": [
            -55.0, -54.5, -56.0, -53.5, -57.0, -53.0, -56.5, -53.5,
            -57.0, -53.0, -56.0, -54.0, -57.5, -52.5, -56.0, -54.0,
            -57.0, -53.0, -56.5, -53.5,
        ],
        "running": [
            -55.0, -52.0, -58.0, -50.0, -60.0, -49.0, -59.0, -51.0,
            -58.0, -52.0, -57.0, -53.0, -59.0, -50.0, -58.0, -52.0,
            -57.0, -53.0, -58.0, -51.0,
        ],
        "approaching": [
            -65.0, -63.0, -61.0, -59.0, -57.0, -55.5, -54.0, -53.0,
            -52.0, -51.5, -51.0, -50.5, -50.0, -49.5, -49.0, -48.5,
            -48.0, -47.5, -47.0, -47.0,
        ],
        "leaving": [
            -47.0, -47.5, -48.0, -49.0, -50.0, -51.0, -52.0, -53.5,
            -55.0, -57.0, -59.0, -61.0, -63.0, -65.0, -67.0, -69.0,
            -71.0, -73.0, -75.0, -77.0,
        ],
    }

    def __init__(self) -> None:
        """Initialize the PatternMatcher with built-in patterns."""
        self._patterns: Dict[str, List[float]] = {}
        # Load built-in patterns
        for name, pattern in self.BUILTIN_PATTERNS.items():
            self._patterns[name] = list(pattern)

    def add_pattern(self, name: str, data: List[float]) -> None:
        """Add a custom pattern to the library.

        Args:
            name: Unique pattern name.
            data: Signal data representing the pattern.
        """
        self._patterns[name] = list(data)

    def remove_pattern(self, name: str) -> bool:
        """Remove a pattern from the library.

        Args:
            name: Name of the pattern to remove.

        Returns:
            True if the pattern was found and removed, False otherwise.
        """
        if name in self._patterns:
            del self._patterns[name]
            return True
        return False

    def list_patterns(self) -> List[str]:
        """List all available pattern names.

        Returns:
            List of pattern names.
        """
        return list(self._patterns.keys())

    def match(
        self,
        data: List[float],
        method: str = "dtw",
    ) -> Dict[str, Any]:
        """Match input data against all patterns in the library.

        Args:
            data: Input signal data to match.
            method: Matching method - 'dtw' (Dynamic Time Warping) or
                    'correlation' (normalized cross-correlation).

        Returns:
            Dictionary with matching results:
                - 'best_match': Name of the best matching pattern
                - 'score': Similarity score (0.0 to 1.0, higher is better)
                - 'all_scores': Dictionary of all pattern scores
                - 'method': Method used
        """
        if not data or not self._patterns:
            return {
                "best_match": "none",
                "score": 0.0,
                "all_scores": {},
                "method": method,
            }

        scores: Dict[str, float] = {}
        for name, pattern in self._patterns.items():
            if method == "dtw":
                distance = self._dtw_distance(data, pattern)
                # Normalize distance to similarity score
                max_dist = max(len(data), len(pattern)) * 10.0
                score = 1.0 - min(distance / max_dist, 1.0)
            else:
                score = self._normalized_correlation(data, pattern)
            scores[name] = round(score, 4)

        best_match = max(scores, key=scores.get)  # type: ignore[arg-type]

        return {
            "best_match": best_match,
            "score": scores[best_match],
            "all_scores": scores,
            "method": method,
        }

    @staticmethod
    def _dtw_distance(seq_a: List[float], seq_b: List[float]) -> float:
        """Calculate Dynamic Time Warping distance between two sequences.

        Uses a memory-efficient implementation with O(n*m) time complexity
        and O(min(n,m)) space complexity.

        Args:
            seq_a: First sequence.
            seq_b: Second sequence.

        Returns:
            DTW distance (lower means more similar).
        """
        n, m = len(seq_a), len(seq_b)

        if n == 0 or m == 0:
            return float("inf")

        # Ensure seq_b is the shorter sequence for memory efficiency
        if m > n:
            seq_a, seq_b = seq_b, seq_a
            n, m = m, n

        # Previous and current row of the DTW matrix
        prev_row = [float("inf")] * (m + 1)
        curr_row = [float("inf")] * (m + 1)
        prev_row[0] = 0.0

        for i in range(1, n + 1):
            curr_row[0] = float("inf")
            for j in range(1, m + 1):
                cost = (seq_a[i - 1] - seq_b[j - 1]) ** 2
                curr_row[j] = cost + min(
                    prev_row[j],       # insertion
                    curr_row[j - 1],   # deletion
                    prev_row[j - 1],   # match
                )
            prev_row, curr_row = curr_row, prev_row

        return math.sqrt(prev_row[m])

    @staticmethod
    def _normalized_correlation(seq_a: List[float], seq_b: List[float]) -> float:
        """Calculate normalized cross-correlation between two sequences.

        Args:
            seq_a: First sequence.
            seq_b: Second sequence.

        Returns:
            Correlation coefficient between -1.0 and 1.0,
            mapped to 0.0 to 1.0 for similarity.
        """
        if len(seq_a) != len(seq_b) or len(seq_a) < 2:
            return 0.0

        n = len(seq_a)
        mean_a = sum(seq_a) / n
        mean_b = sum(seq_b) / n

        num = sum((seq_a[i] - mean_a) * (seq_b[i] - mean_b) for i in range(n))
        den_a = math.sqrt(sum((seq_a[i] - mean_a) ** 2 for i in range(n)))
        den_b = math.sqrt(sum((seq_b[i] - mean_b) ** 2 for i in range(n)))

        if den_a == 0 or den_b == 0:
            return 0.0

        correlation = num / (den_a * den_b)
        # Map [-1, 1] to [0, 1]
        return (correlation + 1.0) / 2.0


# ---------------------------------------------------------------------------
# Trend Detector
# ---------------------------------------------------------------------------

class TrendDetector:
    """Signal trend analysis and anomaly detection.

    Detects trends, sudden changes, and periodicity in WiFi signal data
    to identify environmental changes and potential events.

    Example::

        >>> td = TrendDetector()
        >>> td.add_data(signal_data)
        >>> trend = td.detect_trend()
        >>> changes = td.detect_changepoints()
    """

    def __init__(self, sensitivity: float = 1.0) -> None:
        """Initialize the TrendDetector.

        Args:
            sensitivity: Detection sensitivity multiplier (0.1 to 10.0).
                         Higher values detect more subtle changes.
        """
        self._sensitivity = max(0.1, min(10.0, sensitivity))
        self._data: List[float] = []
        self._baseline_mean: Optional[float] = None
        self._baseline_std: Optional[float] = None

    def add_data(self, values: List[float]) -> None:
        """Add data values for trend analysis.

        Args:
            values: List of RSSI values.
        """
        self._data.extend(values)
        self._update_baseline()

    def set_data(self, values: List[float]) -> None:
        """Replace all stored data.

        Args:
            values: List of RSSI values.
        """
        self._data = list(values)
        self._update_baseline()

    def detect_trend(self, window: int = 20) -> Dict[str, Any]:
        """Detect the overall trend direction and strength.

        Uses linear regression on recent data to determine trend.

        Args:
            window: Number of recent samples to analyze.

        Returns:
            Dictionary with trend information:
                - 'direction': 'rising', 'falling', or 'stable'
                - 'slope': Linear regression slope
                - 'strength': Trend strength (0.0 to 1.0)
                - 'r_squared': Coefficient of determination
        """
        recent = self._data[-window:] if len(self._data) > window else self._data
        if len(recent) < 3:
            return {
                "direction": "stable",
                "slope": 0.0,
                "strength": 0.0,
                "r_squared": 0.0,
            }

        n = len(recent)
        x_mean = (n - 1) / 2.0
        y_mean = sum(recent) / n

        # Linear regression
        numerator = sum((i - x_mean) * (recent[i] - y_mean) for i in range(n))
        denominator = sum((i - x_mean) ** 2 for i in range(n))

        if denominator == 0:
            return {
                "direction": "stable",
                "slope": 0.0,
                "strength": 0.0,
                "r_squared": 0.0,
            }

        slope = numerator / denominator
        intercept = y_mean - slope * x_mean

        # R-squared
        ss_total = sum((recent[i] - y_mean) ** 2 for i in range(n))
        ss_residual = sum(
            (recent[i] - (slope * i + intercept)) ** 2 for i in range(n)
        )
        r_squared = 1.0 - (ss_residual / ss_total) if ss_total > 0 else 0.0

        # Determine direction
        threshold = 0.05 * self._sensitivity
        if slope > threshold:
            direction = "rising"
        elif slope < -threshold:
            direction = "falling"
        else:
            direction = "stable"

        # Strength based on R-squared
        strength = abs(r_squared)

        return {
            "direction": direction,
            "slope": round(slope, 6),
            "strength": round(strength, 4),
            "r_squared": round(r_squared, 4),
        }

    def detect_changepoints(self, threshold: Optional[float] = None) -> List[Dict[str, Any]]:
        """Detect sudden changes (changepoints) in the signal.

        Uses a sliding window approach to detect significant mean shifts.

        Args:
            threshold: Detection threshold in standard deviations.
                      Uses sensitivity-based default if None.

        Returns:
            List of changepoint dictionaries:
                - 'index': Position in the data
                - 'value': Signal value at changepoint
                - 'magnitude': Change magnitude
                - 'direction': 'up' or 'down'
        """
        if len(self._data) < 5:
            return []

        if threshold is None:
            threshold = 2.0 / self._sensitivity

        window = max(5, len(self._data) // 10)
        changepoints: List[Dict[str, Any]] = []

        for i in range(window, len(self._data) - window):
            before = self._data[i - window : i]
            after = self._data[i : i + window]

            mean_before = sum(before) / len(before)
            mean_after = sum(after) / len(after)

            # Combined standard deviation
            var_before = sum((x - mean_before) ** 2 for x in before) / len(before)
            var_after = sum((x - mean_after) ** 2 for x in after) / len(after)
            pooled_std = math.sqrt((var_before + var_after) / 2)

            if pooled_std == 0:
                continue

            # Z-test statistic
            z_stat = abs(mean_after - mean_before) / (pooled_std * math.sqrt(2 / window))

            if z_stat > threshold:
                magnitude = abs(mean_after - mean_before)
                direction = "up" if mean_after > mean_before else "down"

                # Avoid duplicate detections close together
                if not changepoints or i - changepoints[-1]["index"] > window // 2:
                    changepoints.append({
                        "index": i,
                        "value": round(self._data[i], 4),
                        "magnitude": round(magnitude, 4),
                        "direction": direction,
                    })

        return changepoints

    def detect_periodicity(self, max_period: int = 50) -> Dict[str, Any]:
        """Detect periodicity in the signal using autocorrelation.

        Args:
            max_period: Maximum period to check.

        Returns:
            Dictionary with periodicity information:
                - 'is_periodic': Whether periodicity was detected
                - 'period': Detected period in samples
                - 'confidence': Detection confidence (0.0 to 1.0)
                - 'autocorrelation_peaks': List of (lag, correlation) tuples
        """
        if len(self._data) < max_period * 2:
            return {
                "is_periodic": False,
                "period": 0,
                "confidence": 0.0,
                "autocorrelation_peaks": [],
            }

        n = len(self._data)
        mean = sum(self._data) / n
        variance = sum((x - mean) ** 2 for x in self._data) / n

        if variance == 0:
            return {
                "is_periodic": False,
                "period": 0,
                "confidence": 0.0,
                "autocorrelation_peaks": [],
            }

        # Compute autocorrelation for lags 1 to max_period
        autocorr: List[Tuple[int, float]] = []
        for lag in range(1, min(max_period + 1, n // 2)):
            cov = sum(
                (self._data[i] - mean) * (self._data[i + lag] - mean)
                for i in range(n - lag)
            ) / (n - lag)
            corr = cov / variance
            autocorr.append((lag, corr))

        # Find peaks in autocorrelation
        peaks: List[Tuple[int, float]] = []
        for i in range(1, len(autocorr) - 1):
            lag, corr = autocorr[i]
            _, prev_corr = autocorr[i - 1]
            _, next_corr = autocorr[i + 1]
            if corr > prev_corr and corr > next_corr and corr > 0.3:
                peaks.append((lag, corr))

        if not peaks:
            return {
                "is_periodic": False,
                "period": 0,
                "confidence": 0.0,
                "autocorrelation_peaks": [(l, round(c, 4)) for l, c in autocorr[:10]],
            }

        # Find the strongest peak
        best_lag, best_corr = max(peaks, key=lambda x: x[1])

        # Check if the period is consistent (harmonics)
        consistent = False
        for lag, corr in peaks:
            if lag != best_lag and lag % best_lag == 0 and corr > 0.2:
                consistent = True
                break

        confidence = best_corr * (1.5 if consistent else 1.0)
        confidence = min(confidence, 1.0)

        return {
            "is_periodic": confidence > 0.4,
            "period": best_lag,
            "confidence": round(confidence, 4),
            "autocorrelation_peaks": [(l, round(c, 4)) for l, c in autocorr[:10]],
        }

    def get_anomaly_score(self, value: float) -> float:
        """Calculate anomaly score for a single value based on baseline.

        Args:
            value: The value to score.

        Returns:
            Anomaly score (0.0 = normal, higher = more anomalous).
        """
        if self._baseline_mean is None or self._baseline_std is None:
            return 0.0

        if self._baseline_std == 0:
            return 0.0 if value == self._baseline_mean else 1.0

        z_score = abs(value - self._baseline_mean) / self._baseline_std
        return min(z_score / 3.0, 1.0)  # Normalize to [0, 1]

    def _update_baseline(self) -> None:
        """Update baseline statistics from stored data."""
        if len(self._data) < 5:
            return

        self._baseline_mean = sum(self._data) / len(self._data)
        variance = sum(
            (x - self._baseline_mean) ** 2 for x in self._data
        ) / len(self._data)
        self._baseline_std = math.sqrt(variance)

    def clear(self) -> None:
        """Clear all stored data and reset baseline."""
        self._data.clear()
        self._baseline_mean = None
        self._baseline_std = None

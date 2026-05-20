"""
Core sensing engine module for SpaceSense.

Provides the fundamental signal processing and detection capabilities:
- SignalProcessor: WiFi RSSI signal preprocessing
- PresenceDetector: Human presence detection via variance analysis
- ActivityRecognizer: Activity classification via pattern matching
- ZoneMonitor: Multi-zone spatial monitoring
"""

import math
import time
from collections import deque
from typing import Any, Callable, Deque, Dict, List, Optional, Tuple

from spacesense.config import Config


# ---------------------------------------------------------------------------
# Signal Processor
# ---------------------------------------------------------------------------

class SignalProcessor:
    """WiFi RSSI signal preprocessing pipeline.

    Applies sliding window smoothing, outlier filtering, and signal
    normalization to raw RSSI readings for downstream analysis.

    Attributes:
        config: Configuration instance.
        buffer: Circular buffer of raw signal values.
        smoothed_buffer: Circular buffer of smoothed values.

    Example::

        >>> sp = SignalProcessor()
        >>> sp.add_sample(-55.0)
        >>> sp.add_sample(-56.0)
        >>> result = sp.get_processed()
    """

    def __init__(self, config: Optional[Config] = None) -> None:
        """Initialize the SignalProcessor.

        Args:
            config: Optional configuration. Uses defaults if not provided.
        """
        self.config = config or Config()
        sig_cfg = self.config.signal

        self._window_size: int = sig_cfg["window_size"]
        self._smoothing_factor: float = sig_cfg["smoothing_factor"]
        self._outlier_threshold: float = sig_cfg["outlier_threshold"]
        self._norm_range: Tuple[float, float] = tuple(sig_cfg["normalization_range"])
        self._max_buffer: int = sig_cfg["max_buffer_size"]

        self.buffer: Deque[float] = deque(maxlen=self._max_buffer)
        self.smoothed_buffer: Deque[float] = deque(maxlen=self._max_buffer)
        self._last_smoothed: Optional[float] = None
        self._timestamps: Deque[float] = deque(maxlen=self._max_buffer)

    def add_sample(self, rssi: float, timestamp: Optional[float] = None) -> Dict[str, Any]:
        """Add a raw RSSI sample and process it.

        Args:
            rssi: Raw RSSI value in dBm (typically -100 to -20).
            timestamp: Optional Unix timestamp. Uses current time if None.

        Returns:
            Dictionary with keys:
                - 'raw': Original RSSI value
                - 'filtered': Value after outlier filtering
                - 'smoothed': Value after smoothing
                - 'normalized': Value normalized to [0, 1]
                - 'timestamp': Sample timestamp
        """
        if timestamp is None:
            timestamp = time.time()

        # Store raw value
        self.buffer.append(rssi)
        self._timestamps.append(timestamp)

        # Step 1: Outlier filtering using Z-score
        filtered = self._filter_outlier(rssi)

        # Step 2: Exponential moving average smoothing
        smoothed = self._smooth(filtered)

        # Step 3: Normalization
        normalized = self._normalize(smoothed)

        self.smoothed_buffer.append(smoothed)
        self._last_smoothed = smoothed

        return {
            "raw": rssi,
            "filtered": filtered,
            "smoothed": smoothed,
            "normalized": normalized,
            "timestamp": timestamp,
        }

    def get_processed(self) -> List[Dict[str, Any]]:
        """Get all processed samples in the buffer.

        Returns:
            List of processed sample dictionaries.
        """
        result: List[Dict[str, Any]] = []
        for i, (raw, ts) in enumerate(zip(self.buffer, self._timestamps)):
            result.append({
                "raw": raw,
                "smoothed": self.smoothed_buffer[i] if i < len(self.smoothed_buffer) else raw,
                "timestamp": ts,
            })
        return result

    def get_recent(self, count: int = 10) -> List[float]:
        """Get the most recent smoothed values.

        Args:
            count: Number of recent values to return.

        Returns:
            List of recent smoothed RSSI values.
        """
        return list(self.smoothed_buffer)[-count:]

    def get_variance(self, window: Optional[int] = None) -> float:
        """Calculate the variance of recent smoothed values.

        Args:
            window: Window size for variance calculation. Uses default if None.

        Returns:
            Variance of the recent smoothed values, or 0.0 if insufficient data.
        """
        w = window or self._window_size
        data = list(self.smoothed_buffer)[-w:]
        if len(data) < 2:
            return 0.0
        mean = sum(data) / len(data)
        return sum((x - mean) ** 2 for x in data) / len(data)

    def get_mean(self, window: Optional[int] = None) -> float:
        """Calculate the mean of recent smoothed values.

        Args:
            window: Window size for mean calculation. Uses default if None.

        Returns:
            Mean of the recent smoothed values, or 0.0 if no data.
        """
        w = window or self._window_size
        data = list(self.smoothed_buffer)[-w:]
        if not data:
            return 0.0
        return sum(data) / len(data)

    def get_std(self, window: Optional[int] = None) -> float:
        """Calculate the standard deviation of recent smoothed values.

        Args:
            window: Window size. Uses default if None.

        Returns:
            Standard deviation of recent smoothed values.
        """
        return math.sqrt(self.get_variance(window))

    def reset(self) -> None:
        """Clear all buffers and reset internal state."""
        self.buffer.clear()
        self.smoothed_buffer.clear()
        self._timestamps.clear()
        self._last_smoothed = None

    def _filter_outlier(self, value: float) -> float:
        """Filter outliers using Z-score method.

        Values more than outlier_threshold standard deviations from the mean
        are replaced with the mean value.

        Args:
            value: The value to filter.

        Returns:
            Filtered value.
        """
        data = list(self.buffer)
        if len(data) < 3:
            return value

        mean = sum(data) / len(data)
        variance = sum((x - mean) ** 2 for x in data) / len(data)
        std = math.sqrt(variance) if variance > 0 else 1.0

        if std == 0:
            return value

        z_score = abs(value - mean) / std
        if z_score > self._outlier_threshold:
            return mean
        return value

    def _smooth(self, value: float) -> float:
        """Apply exponential moving average smoothing.

        Args:
            value: The value to smooth.

        Returns:
            Smoothed value.
        """
        if self._last_smoothed is None:
            return value
        alpha = self._smoothing_factor
        return alpha * value + (1 - alpha) * self._last_smoothed

    def _normalize(self, value: float) -> float:
        """Normalize a value to the [0, 1] range.

        Args:
            value: The value to normalize.

        Returns:
            Normalized value between 0 and 1.
        """
        min_val, max_val = self._norm_range
        if max_val == min_val:
            return 0.5
        return max(0.0, min(1.0, (value - min_val) / (max_val - min_val)))


# ---------------------------------------------------------------------------
# Presence Detector
# ---------------------------------------------------------------------------

class PresenceDetector:
    """Human presence detection based on WiFi RSSI variance analysis.

    Detects whether a human is present in the monitored space by analyzing
    the variance and patterns in WiFi signal strength. Uses dynamic threshold
    adaptation and supports multi-sensor fusion.

    Attributes:
        is_present: Whether presence is currently detected.
        confidence: Detection confidence score (0.0 to 1.0).
        history: History of detection results.

    Example::

        >>> pd = PresenceDetector()
        >>> for rssi in sensor_readings:
        ...     result = pd.update(rssi)
        ...     print(result['present'], result['confidence'])
    """

    def __init__(self, config: Optional[Config] = None) -> None:
        """Initialize the PresenceDetector.

        Args:
            config: Optional configuration. Uses defaults if not provided.
        """
        self.config = config or Config()
        pres_cfg = self.config.presence

        self._variance_threshold: float = pres_cfg["variance_threshold"]
        self._min_samples: int = pres_cfg["min_samples"]
        self._confidence_threshold: float = pres_cfg["confidence_threshold"]
        self._adaptation_rate: float = pres_cfg["adaptation_rate"]
        self._cooldown: int = pres_cfg["cooldown_seconds"]

        self._processor = SignalProcessor(self.config)
        self._baseline_variance: float = 0.0
        self._baseline_samples: int = 0
        self._presence_count: int = 0
        self._absence_count: int = 0
        self._last_change_time: float = 0.0
        self._sensor_data: Dict[str, SignalProcessor] = {}

        self.is_present: bool = False
        self.confidence: float = 0.0
        self.history: List[Dict[str, Any]] = []

    def update(self, rssi: float, sensor_id: str = "default") -> Dict[str, Any]:
        """Update presence detection with a new RSSI reading.

        Args:
            rssi: RSSI value in dBm.
            sensor_id: Identifier for the sensor/source.

        Returns:
            Dictionary with detection results:
                - 'present': Boolean indicating presence detected
                - 'confidence': Confidence score (0.0 to 1.0)
                - 'variance': Current signal variance
                - 'threshold': Current adaptive threshold
                - 'sensor_id': Source sensor identifier
                - 'timestamp': Detection timestamp
        """
        timestamp = time.time()

        # Get or create processor for this sensor
        if sensor_id not in self._sensor_data:
            self._sensor_data[sensor_id] = SignalProcessor(self.config)

        processor = self._sensor_data[sensor_id]
        processed = processor.add_sample(rssi, timestamp)

        variance = processor.get_variance()

        # Adaptive threshold
        self._update_baseline(variance)

        # Dynamic threshold: baseline + configured threshold
        dynamic_threshold = self._baseline_variance + self._variance_threshold

        # Presence scoring
        if variance > dynamic_threshold:
            self._presence_count += 1
            self._absence_count = 0
        else:
            self._absence_count += 1
            if self._presence_count > 0:
                self._presence_count = max(0, self._presence_count - 1)

        # Calculate confidence
        total = self._presence_count + self._absence_count
        if total > 0:
            raw_confidence = self._presence_count / total
            # Smooth confidence
            self.confidence = 0.7 * self.confidence + 0.3 * raw_confidence
        else:
            self.confidence = 0.0

        # State transition with cooldown
        new_state = (
            self.confidence >= self._confidence_threshold
            and processor.get_mean() != 0.0
        )

        if new_state != self.is_present:
            if timestamp - self._last_change_time >= self._cooldown:
                self.is_present = new_state
                self._last_change_time = timestamp

        result = {
            "present": self.is_present,
            "confidence": round(self.confidence, 4),
            "variance": round(variance, 4),
            "threshold": round(dynamic_threshold, 4),
            "sensor_id": sensor_id,
            "timestamp": timestamp,
        }

        self.history.append(result)
        if len(self.history) > self.config.alerts["max_history"]:
            self.history = self.history[-self.config.alerts["max_history"]:]

        return result

    def update_multi(self, readings: Dict[str, float]) -> Dict[str, Any]:
        """Update with multiple sensor readings and fuse results.

        Args:
            readings: Dictionary mapping sensor_id to RSSI value.

        Returns:
            Fused detection result dictionary.
        """
        results = []
        for sensor_id, rssi in readings.items():
            result = self.update(rssi, sensor_id)
            results.append(result)

        if not results:
            return {
                "present": False,
                "confidence": 0.0,
                "variance": 0.0,
                "threshold": 0.0,
                "sensor_id": "fused",
                "timestamp": time.time(),
            }

        # Fusion: weighted average of confidence
        total_confidence = sum(r["confidence"] for r in results)
        avg_confidence = total_confidence / len(results)

        # Fusion: majority voting for presence
        present_count = sum(1 for r in results if r["present"])
        fused_present = present_count > len(results) / 2

        self.is_present = fused_present
        self.confidence = avg_confidence

        return {
            "present": fused_present,
            "confidence": round(avg_confidence, 4),
            "variance": round(sum(r["variance"] for r in results) / len(results), 4),
            "threshold": round(sum(r["threshold"] for r in results) / len(results), 4),
            "sensor_id": "fused",
            "timestamp": time.time(),
        }

    def _update_baseline(self, variance: float) -> None:
        """Update the baseline variance using exponential moving average.

        Args:
            variance: Current variance measurement.
        """
        if self._baseline_samples < self._min_samples:
            # Accumulate baseline during initial period
            self._baseline_variance = (
                self._baseline_variance * self._baseline_samples + variance
            ) / (self._baseline_samples + 1)
            self._baseline_samples += 1
        else:
            # Slowly adapt baseline
            self._baseline_variance += self._adaptation_rate * (
                variance - self._baseline_variance
            )

    def reset(self) -> None:
        """Reset all detection state."""
        self._processor.reset()
        self._sensor_data.clear()
        self._baseline_variance = 0.0
        self._baseline_samples = 0
        self._presence_count = 0
        self._absence_count = 0
        self._last_change_time = 0.0
        self.is_present = False
        self.confidence = 0.0
        self.history.clear()


# ---------------------------------------------------------------------------
# Activity Recognizer
# ---------------------------------------------------------------------------

class ActivityRecognizer:
    """Human activity recognition based on WiFi RSSI signal pattern matching.

    Classifies human activities (still, walking, running, sitting, etc.)
    by analyzing patterns in WiFi signal fluctuations.

    Attributes:
        current_activity: Currently recognized activity.
        confidence: Recognition confidence score.
        history: History of recognition results.

    Example::

        >>> ar = ActivityRecognizer()
        >>> for rssi in sensor_readings:
        ...     result = ar.update(rssi)
        ...     print(result['activity'], result['confidence'])
    """

    # Predefined activity signal patterns (variance, fluctuation_rate, energy)
    ACTIVITY_PATTERNS: Dict[str, Dict[str, float]] = {
        "still": {
            "variance": 0.5,
            "fluctuation_rate": 0.1,
            "energy": 0.2,
            "mean_shift": 0.0,
        },
        "sitting": {
            "variance": 1.0,
            "fluctuation_rate": 0.2,
            "energy": 0.3,
            "mean_shift": 0.5,
        },
        "walking": {
            "variance": 3.0,
            "fluctuation_rate": 0.6,
            "energy": 0.6,
            "mean_shift": 1.5,
        },
        "running": {
            "variance": 6.0,
            "fluctuation_rate": 0.9,
            "energy": 0.9,
            "mean_shift": 3.0,
        },
        "approaching": {
            "variance": 2.5,
            "fluctuation_rate": 0.5,
            "energy": 0.5,
            "mean_shift": -2.0,
        },
        "leaving": {
            "variance": 2.5,
            "fluctuation_rate": 0.5,
            "energy": 0.5,
            "mean_shift": 2.0,
        },
        "falling": {
            "variance": 8.0,
            "fluctuation_rate": 1.0,
            "energy": 1.0,
            "mean_shift": 5.0,
        },
    }

    def __init__(self, config: Optional[Config] = None) -> None:
        """Initialize the ActivityRecognizer.

        Args:
            config: Optional configuration. Uses defaults if not provided.
        """
        self.config = config or Config()
        act_cfg = self.config.activity

        self._pattern_window: int = act_cfg["pattern_window"]
        self._classification_window: int = act_cfg["classification_window"]
        self._min_confidence: float = act_cfg["min_confidence"]

        self._processor = SignalProcessor(self.config)
        self._buffer: Deque[float] = deque(maxlen=self._classification_window * 2)
        self._prev_mean: float = 0.0

        self.current_activity: str = "unknown"
        self.confidence: float = 0.0
        self.history: List[Dict[str, Any]] = []

    def update(self, rssi: float, timestamp: Optional[float] = None) -> Dict[str, Any]:
        """Update activity recognition with a new RSSI reading.

        Args:
            rssi: RSSI value in dBm.
            timestamp: Optional timestamp.

        Returns:
            Dictionary with recognition results:
                - 'activity': Recognized activity name
                - 'confidence': Confidence score (0.0 to 1.0)
                - 'features': Extracted signal features
                - 'all_scores': Scores for all activity types
                - 'timestamp': Recognition timestamp
        """
        if timestamp is None:
            timestamp = time.time()

        processed = self._processor.add_sample(rssi, timestamp)
        self._buffer.append(processed["smoothed"])

        if len(self._buffer) < self._pattern_window:
            return {
                "activity": "unknown",
                "confidence": 0.0,
                "features": {},
                "all_scores": {},
                "timestamp": timestamp,
            }

        # Extract features from recent signal
        features = self._extract_features()

        # Match against activity patterns
        scores = self._match_patterns(features)

        # Find best match
        best_activity = max(scores, key=scores.get)  # type: ignore[arg-type]
        best_score = scores[best_activity]

        # Smooth activity transition
        if best_score >= self._min_confidence:
            self.current_activity = best_activity
            self.confidence = best_score

        result = {
            "activity": self.current_activity,
            "confidence": round(self.confidence, 4),
            "features": {k: round(v, 4) for k, v in features.items()},
            "all_scores": {k: round(v, 4) for k, v in scores.items()},
            "timestamp": timestamp,
        }

        self.history.append(result)
        if len(self.history) > self.config.alerts["max_history"]:
            self.history = self.history[-self.config.alerts["max_history"]:]

        return result

    def _extract_features(self) -> Dict[str, float]:
        """Extract signal features for activity classification.

        Returns:
            Dictionary of extracted features:
                - variance: Signal variance
                - fluctuation_rate: Rate of sign changes
                - energy: Signal energy (sum of squared values relative to mean)
                - mean_shift: Change in mean from previous window
        """
        data = list(self._buffer)[-self._pattern_window:]
        if len(data) < 2:
            return {
                "variance": 0.0,
                "fluctuation_rate": 0.0,
                "energy": 0.0,
                "mean_shift": 0.0,
            }

        mean = sum(data) / len(data)
        variance = sum((x - mean) ** 2 for x in data) / len(data)

        # Fluctuation rate: proportion of sign changes in differences
        diffs = [data[i + 1] - data[i] for i in range(len(data) - 1)]
        sign_changes = sum(
            1 for i in range(len(diffs) - 1)
            if diffs[i] * diffs[i + 1] < 0
        )
        fluctuation_rate = sign_changes / max(len(diffs) - 1, 1)

        # Energy: normalized sum of squared deviations
        max_possible_energy = (max(data) - min(data)) ** 2 * len(data)
        energy = variance * len(data) / max_possible_energy if max_possible_energy > 0 else 0.0

        # Mean shift from previous window
        current_mean = mean
        mean_shift = abs(current_mean - self._prev_mean)
        self._prev_mean = current_mean

        return {
            "variance": variance,
            "fluctuation_rate": fluctuation_rate,
            "energy": energy,
            "mean_shift": mean_shift,
        }

    def _match_patterns(self, features: Dict[str, float]) -> Dict[str, float]:
        """Match extracted features against predefined activity patterns.

        Uses normalized Euclidean distance to compute similarity scores.

        Args:
            features: Extracted signal features.

        Returns:
            Dictionary mapping activity names to similarity scores (0.0 to 1.0).
        """
        scores: Dict[str, float] = {}

        for activity, pattern in self.ACTIVITY_PATTERNS.items():
            distance = 0.0
            weight_sum = 0.0

            for feature_name, feature_value in features.items():
                if feature_name in pattern:
                    pattern_value = pattern[feature_name]
                    # Normalize distance by expected range
                    max_range = max(abs(pattern_value) * 2, 1.0)
                    normalized_dist = abs(feature_value - pattern_value) / max_range
                    distance += normalized_dist
                    weight_sum += 1.0

            if weight_sum > 0:
                avg_distance = distance / weight_sum
                # Convert distance to similarity score (0 to 1)
                score = 1.0 / (1.0 + avg_distance)
                scores[activity] = score
            else:
                scores[activity] = 0.0

        return scores

    def reset(self) -> None:
        """Reset all recognition state."""
        self._processor.reset()
        self._buffer.clear()
        self._prev_mean = 0.0
        self.current_activity = "unknown"
        self.confidence = 0.0
        self.history.clear()


# ---------------------------------------------------------------------------
# Zone Monitor
# ---------------------------------------------------------------------------

class ZoneMonitor:
    """Multi-zone spatial monitoring for WiFi-based presence tracking.

    Monitors multiple zones simultaneously, detects movement between zones,
    and tracks dwell time in each zone.

    Attributes:
        zones: Dictionary of monitored zones and their states.
        current_zone: The zone with the most recent activity.
        transitions: History of zone transitions.

    Example::

        >>> zm = ZoneMonitor(zone_names=["living_room", "bedroom", "kitchen"])
        >>> zm.update("living_room", -55.0)
        >>> zm.update("kitchen", -60.0)
        >>> print(zm.get_zone_status())
    """

    def __init__(
        self,
        zone_names: Optional[List[str]] = None,
        config: Optional[Config] = None,
    ) -> None:
        """Initialize the ZoneMonitor.

        Args:
            zone_names: List of zone names to monitor.
            config: Optional configuration. Uses defaults if not provided.
        """
        self.config = config or Config()
        zone_cfg = self.config.zones

        self._max_zones: int = zone_cfg["max_zones"]
        self._transition_timeout: int = zone_cfg["transition_timeout"]
        self._dwell_window: int = zone_cfg["dwell_time_window"]

        self._detectors: Dict[str, PresenceDetector] = {}
        self._activities: Dict[str, ActivityRecognizer] = {}
        self._zone_entry_times: Dict[str, float] = {}
        self._zone_dwell_samples: Dict[str, int] = {}

        self.zones: Dict[str, Dict[str, Any]] = {}
        self.current_zone: Optional[str] = None
        self.transitions: List[Dict[str, Any]] = []

        if zone_names:
            for name in zone_names[:self._max_zones]:
                self.add_zone(name)

    def add_zone(self, name: str) -> None:
        """Add a new monitoring zone.

        Args:
            name: Unique zone name.

        Raises:
            ValueError: If the zone already exists or max zones exceeded.
        """
        if name in self.zones:
            raise ValueError(f"Zone '{name}' already exists")
        if len(self.zones) >= self._max_zones:
            raise ValueError(f"Maximum number of zones ({self._max_zones}) exceeded")

        self.zones[name] = {
            "name": name,
            "present": False,
            "confidence": 0.0,
            "activity": "unknown",
            "dwell_time": 0.0,
            "sample_count": 0,
            "last_update": 0.0,
        }
        self._detectors[name] = PresenceDetector(self.config)
        self._activities[name] = ActivityRecognizer(self.config)
        self._zone_entry_times[name] = 0.0
        self._zone_dwell_samples[name] = 0

    def update(self, zone_name: str, rssi: float) -> Dict[str, Any]:
        """Update a zone with a new RSSI reading.

        Args:
            zone_name: Name of the zone to update.
            rssi: RSSI value in dBm.

        Returns:
            Updated zone status dictionary.

        Raises:
            ValueError: If the zone does not exist.
        """
        if zone_name not in self.zones:
            raise ValueError(f"Zone '{zone_name}' does not exist")

        timestamp = time.time()

        # Update presence detection
        presence_result = self._detectors[zone_name].update(rssi)

        # Update activity recognition
        activity_result = self._activities[zone_name].update(rssi, timestamp)

        # Track dwell time
        was_present = self.zones[zone_name]["present"]
        is_present = presence_result["present"]

        if is_present and not was_present:
            # Entered zone
            self._zone_entry_times[zone_name] = timestamp
            self._zone_dwell_samples[zone_name] = 0

        if is_present:
            self._zone_dwell_samples[zone_name] += 1

        dwell_time = 0.0
        if is_present and self._zone_entry_times[zone_name] > 0:
            dwell_time = timestamp - self._zone_entry_times[zone_name]

        # Update zone state
        self.zones[zone_name].update({
            "present": is_present,
            "confidence": presence_result["confidence"],
            "activity": activity_result["activity"],
            "dwell_time": round(dwell_time, 1),
            "sample_count": self.zones[zone_name]["sample_count"] + 1,
            "last_update": timestamp,
        })

        # Detect zone transitions
        if is_present and self.current_zone != zone_name:
            if self.current_zone is not None:
                self.transitions.append({
                    "from_zone": self.current_zone,
                    "to_zone": zone_name,
                    "timestamp": timestamp,
                })
            self.current_zone = zone_name

        # Clear current zone if no zone has presence
        any_present = any(z["present"] for z in self.zones.values())
        if not any_present:
            self.current_zone = None

        return dict(self.zones[zone_name])

    def get_zone_status(self, zone_name: Optional[str] = None) -> Dict[str, Any]:
        """Get the current status of one or all zones.

        Args:
            zone_name: Specific zone name, or None for all zones.

        Returns:
            Zone status dictionary or dictionary of all zone statuses.
        """
        if zone_name is not None:
            if zone_name not in self.zones:
                raise ValueError(f"Zone '{zone_name}' does not exist")
            return dict(self.zones[zone_name])

        return {name: dict(status) for name, status in self.zones.items()}

    def get_occupied_zones(self) -> List[str]:
        """Get list of zones where presence is currently detected.

        Returns:
            List of zone names with detected presence.
        """
        return [name for name, status in self.zones.items() if status["present"]]

    def get_heatmap_data(self) -> List[List[float]]:
        """Generate heatmap data for zone visualization.

        Returns:
            2D list of confidence values (0.0 to 1.0) for each zone.
        """
        values = [status["confidence"] for status in self.zones.values()]
        if not values:
            return [[0.0]]

        # Arrange in a grid
        cols = max(1, math.ceil(math.sqrt(len(values))))
        rows = math.ceil(len(values) / cols)

        grid: List[List[float]] = []
        for r in range(rows):
            row: List[float] = []
            for c in range(cols):
                idx = r * cols + c
                if idx < len(values):
                    row.append(values[idx])
                else:
                    row.append(0.0)
            grid.append(row)

        return grid

    def get_summary(self) -> Dict[str, Any]:
        """Get a summary of all zone monitoring state.

        Returns:
            Summary dictionary with zone counts, transitions, etc.
        """
        return {
            "total_zones": len(self.zones),
            "occupied_zones": self.get_occupied_zones(),
            "current_zone": self.current_zone,
            "total_transitions": len(self.transitions),
            "recent_transitions": self.transitions[-10:],
            "zone_details": self.get_zone_status(),
        }

    def reset(self) -> None:
        """Reset all zone monitoring state."""
        for detector in self._detectors.values():
            detector.reset()
        for activity in self._activities.values():
            activity.reset()
        for zone in self.zones.values():
            zone.update({
                "present": False,
                "confidence": 0.0,
                "activity": "unknown",
                "dwell_time": 0.0,
                "sample_count": 0,
                "last_update": 0.0,
            })
        self._zone_entry_times = {k: 0.0 for k in self._zone_entry_times}
        self._zone_dwell_samples = {k: 0 for k in self._zone_dwell_samples}
        self.current_zone = None
        self.transitions.clear()

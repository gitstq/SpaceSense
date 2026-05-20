"""
Alert management module for SpaceSense.

Provides multi-level alerting with configurable rules, multiple output
channels (console, file, callback), and alert history tracking.
"""

import json
import os
import time
from typing import Any, Callable, Dict, List, Optional


class AlertManager:
    """Multi-channel alert management system.

    Supports multiple alert levels, configurable rules, and three output
    channels: console output, file logging, and callback functions.

    Attributes:
        history: List of triggered alert records.

    Example::

        >>> am = AlertManager()
        >>> am.add_rule("high_variance", "warning", lambda ctx: ctx.get("variance", 0) > 5.0)
        >>> am.evaluate({"variance": 6.0, "presence": True})
        >>> print(am.history[-1])
    """

    LEVEL_PRIORITY = {"info": 0, "warning": 1, "critical": 2}

    def __init__(
        self,
        config: Optional[Dict[str, Any]] = None,
        console_output: bool = True,
        file_logging: bool = False,
        log_file: str = "spacesense_alerts.log",
        max_history: int = 100,
    ) -> None:
        """Initialize the AlertManager.

        Args:
            config: Optional configuration dictionary.
            console_output: Whether to print alerts to console.
            file_logging: Whether to log alerts to a file.
            log_file: Path to the alert log file.
            max_history: Maximum number of alerts to keep in history.
        """
        if config:
            self._console_output = config.get("console_output", console_output)
            self._file_logging = config.get("file_logging", file_logging)
            self._log_file = config.get("log_file", log_file)
            self._max_history = config.get("max_history", max_history)
            self._enabled = config.get("enabled", True)
            self._valid_levels = set(config.get("levels", ["info", "warning", "critical"]))
        else:
            self._console_output = console_output
            self._file_logging = file_logging
            self._log_file = log_file
            self._max_history = max_history
            self._enabled = True
            self._valid_levels = {"info", "warning", "critical"}

        self._rules: List[Dict[str, Any]] = []
        self._callbacks: List[Callable[[Dict[str, Any]], None]] = []
        self.history: List[Dict[str, Any]] = []

        # Ensure log directory exists if file logging is enabled
        if self._file_logging:
            log_dir = os.path.dirname(self._log_file)
            if log_dir:
                os.makedirs(log_dir, exist_ok=True)

    def add_rule(
        self,
        name: str,
        level: str,
        condition: Callable[[Dict[str, Any]], bool],
        message_template: str = "",
        cooldown: float = 5.0,
    ) -> None:
        """Add an alert rule.

        Args:
            name: Unique rule name.
            level: Alert level ('info', 'warning', or 'critical').
            condition: Callable that takes a context dict and returns True
                       if the alert should trigger.
            message_template: Message template string. Can use {name}, {level},
                             and any key from the context dict.
            cooldown: Minimum seconds between repeated triggers of this rule.

        Raises:
            ValueError: If level is invalid.
        """
        if level not in self._valid_levels:
            raise ValueError(
                f"Invalid alert level '{level}'. Must be one of: {self._valid_levels}"
            )

        self._rules.append({
            "name": name,
            "level": level,
            "condition": condition,
            "message_template": message_template or f"Alert [{name}]: {level} triggered",
            "cooldown": cooldown,
            "last_triggered": 0.0,
        })

    def remove_rule(self, name: str) -> bool:
        """Remove an alert rule by name.

        Args:
            name: Name of the rule to remove.

        Returns:
            True if the rule was found and removed, False otherwise.
        """
        for i, rule in enumerate(self._rules):
            if rule["name"] == name:
                self._rules.pop(i)
                return True
        return False

    def add_callback(self, callback: Callable[[Dict[str, Any]], None]) -> None:
        """Add a callback function to be called when an alert triggers.

        Args:
            callback: Function that accepts an alert dictionary.
        """
        self._callbacks.append(callback)

    def remove_callback(self, callback: Callable[[Dict[str, Any]], None]) -> bool:
        """Remove a callback function.

        Args:
            callback: The callback function to remove.

        Returns:
            True if found and removed, False otherwise.
        """
        for i, cb in enumerate(self._callbacks):
            if cb is callback:
                self._callbacks.pop(i)
                return True
        return False

    def evaluate(self, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Evaluate all rules against the given context.

        Args:
            context: Dictionary of current sensor/state data.

        Returns:
            List of triggered alert dictionaries.
        """
        if not self._enabled:
            return []

        triggered: List[Dict[str, Any]] = []
        now = time.time()

        for rule in self._rules:
            # Check cooldown
            if now - rule["last_triggered"] < rule["cooldown"]:
                continue

            try:
                if rule["condition"](context):
                    alert = self._create_alert(rule, context, now)
                    self._emit_alert(alert)
                    rule["last_triggered"] = now
                    triggered.append(alert)
            except Exception:
                # Silently skip rules that raise exceptions
                continue

        return triggered

    def trigger(
        self,
        level: str,
        message: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Manually trigger an alert.

        Args:
            level: Alert level ('info', 'warning', or 'critical').
            message: Alert message.
            context: Optional context data.

        Returns:
            The created alert dictionary.
        """
        alert = {
            "level": level,
            "message": message,
            "rule_name": "manual",
            "timestamp": time.time(),
            "context": context or {},
        }
        self._emit_alert(alert)
        return alert

    def get_history(
        self,
        level: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Get alert history, optionally filtered by level.

        Args:
            level: Filter by alert level. None for all levels.
            limit: Maximum number of records to return.

        Returns:
            List of alert dictionaries, most recent first.
        """
        history = self.history
        if level is not None:
            history = [a for a in history if a["level"] == level]
        return list(reversed(history[-limit:]))

    def clear_history(self) -> None:
        """Clear all alert history."""
        self.history.clear()

    def get_stats(self) -> Dict[str, Any]:
        """Get alert statistics.

        Returns:
            Dictionary with alert counts by level and rule.
        """
        stats: Dict[str, Any] = {
            "total": len(self.history),
            "by_level": {},
            "by_rule": {},
            "rules_configured": len(self._rules),
            "callbacks_registered": len(self._callbacks),
        }

        for level in self._valid_levels:
            stats["by_level"][level] = sum(
                1 for a in self.history if a["level"] == level
            )

        rule_counts: Dict[str, int] = {}
        for alert in self.history:
            name = alert.get("rule_name", "manual")
            rule_counts[name] = rule_counts.get(name, 0) + 1
        stats["by_rule"] = rule_counts

        return stats

    def _create_alert(
        self,
        rule: Dict[str, Any],
        context: Dict[str, Any],
        timestamp: float,
    ) -> Dict[str, Any]:
        """Create an alert dictionary from a triggered rule.

        Args:
            rule: The rule that was triggered.
            context: Evaluation context.
            timestamp: Alert timestamp.

        Returns:
            Alert dictionary.
        """
        try:
            message = rule["message_template"].format(
                name=rule["name"],
                level=rule["level"],
                **context,
            )
        except (KeyError, IndexError):
            message = rule["message_template"]

        return {
            "level": rule["level"],
            "message": message,
            "rule_name": rule["name"],
            "timestamp": timestamp,
            "context": dict(context),
        }

    def _emit_alert(self, alert: Dict[str, Any]) -> None:
        """Send an alert to all configured output channels.

        Args:
            alert: Alert dictionary to emit.
        """
        # Add to history
        self.history.append(alert)
        if len(self.history) > self._max_history:
            self.history = self.history[-self._max_history:]

        # Console output
        if self._console_output:
            self._console_emit(alert)

        # File logging
        if self._file_logging:
            self._file_emit(alert)

        # Callbacks
        for callback in self._callbacks:
            try:
                callback(alert)
            except Exception:
                continue

    @staticmethod
    def _console_emit(alert: Dict[str, Any]) -> None:
        """Print alert to console with level-based formatting.

        Args:
            alert: Alert dictionary.
        """
        level = alert["level"]
        message = alert["message"]
        timestamp_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(alert["timestamp"]))

        prefix_map = {
            "info": "[INFO]",
            "warning": "[WARN]",
            "critical": "[CRIT]",
        }
        prefix = prefix_map.get(level, "[????]")

        print(f"{timestamp_str} {prefix} {message}")

    @staticmethod
    def _file_emit(alert: Dict[str, Any]) -> None:
        """Append alert to log file as JSON.

        Args:
            alert: Alert dictionary.
        """
        try:
            log_entry = json.dumps(alert, ensure_ascii=False, default=str)
            with open(alert.get("_log_file", "spacesense_alerts.log"), "a", encoding="utf-8") as f:
                f.write(log_entry + "\n")
        except (OSError, IOError):
            pass

    def setup_default_rules(self) -> None:
        """Configure a set of sensible default alert rules.

        Adds rules for:
        - High signal variance (possible activity)
        - Presence detected
        - Activity change
        - Signal loss (no data)
        - Critical signal drop
        """
        self.add_rule(
            name="high_variance",
            level="info",
            condition=lambda ctx: ctx.get("variance", 0) > 3.0,
            message_template="High signal variance detected: {variance:.2f} dBm",
            cooldown=10.0,
        )

        self.add_rule(
            name="presence_detected",
            level="info",
            condition=lambda ctx: ctx.get("present", False) is True,
            message_template="Human presence detected (confidence: {confidence:.2f})",
            cooldown=30.0,
        )

        self.add_rule(
            name="activity_change",
            level="info",
            condition=lambda ctx: ctx.get("activity", "unknown") != ctx.get("prev_activity", "unknown"),
            message_template="Activity changed: {prev_activity} -> {activity}",
            cooldown=5.0,
        )

        self.add_rule(
            name="signal_loss",
            level="warning",
            condition=lambda ctx: ctx.get("signal_quality", 1.0) < 0.1,
            message_template="Signal quality degraded: {signal_quality:.2f}",
            cooldown=30.0,
        )

        self.add_rule(
            name="critical_variance",
            level="critical",
            condition=lambda ctx: ctx.get("variance", 0) > 10.0,
            message_template="Critical signal variance: {variance:.2f} - possible fall detected!",
            cooldown=10.0,
        )

        self.add_rule(
            name="fall_detected",
            level="critical",
            condition=lambda ctx: ctx.get("activity") == "falling" and ctx.get("confidence", 0) > 0.7,
            message_template="FALL DETECTED! Confidence: {confidence:.2f}",
            cooldown=30.0,
        )

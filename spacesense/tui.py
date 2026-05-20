"""
Terminal User Interface (TUI) dashboard for SpaceSense.

Provides a real-time visual dashboard using curses (with graceful fallback
to plain text output when curses is unavailable).

Panels:
- Signal waveform (ASCII art)
- Presence detection status
- Activity recognition results
- Zone monitoring heatmap
- Alert notifications
- Statistics summary

Keyboard controls:
- q: Quit
- p: Pause/Resume
- +: Increase sensitivity
- -: Decrease sensitivity
- r: Reset statistics
- h: Toggle help
"""

import os
import sys
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

from spacesense.utils import Color, create_heatmap, create_waveform, format_duration


class TextDashboard:
    """Plain text fallback dashboard when curses is not available.

    Outputs a formatted text dashboard to stdout, suitable for piping
    or environments without curses support.

    Example::

        >>> dash = TextDashboard()
        >>> dash.update_signal([-55, -56, -54, -57])
        >>> dash.update_presence(True, 0.85)
        >>> dash.render()
    """

    def __init__(self, refresh_rate: float = 0.5) -> None:
        """Initialize the TextDashboard.

        Args:
            refresh_rate: Minimum seconds between refreshes.
        """
        self._refresh_rate = refresh_rate
        self._last_refresh = 0.0
        self._paused = False
        self._sensitivity = 1.0
        self._sample_count = 0
        self._start_time = time.time()

        self._signal_data: List[float] = []
        self._presence: Dict[str, Any] = {
            "present": False, "confidence": 0.0,
        }
        self._activity: Dict[str, Any] = {
            "activity": "unknown", "confidence": 0.0,
        }
        self._zones: Dict[str, Any] = {}
        self._alerts: List[Dict[str, Any]] = []
        self._stats: Dict[str, Any] = {}

    def update_signal(self, data: List[float]) -> None:
        """Update signal waveform data.

        Args:
            data: Recent signal values.
        """
        self._signal_data = data[-80:]  # Keep last 80 samples
        self._sample_count += 1

    def update_presence(self, present: bool, confidence: float) -> None:
        """Update presence detection status.

        Args:
            present: Whether presence is detected.
            confidence: Detection confidence.
        """
        self._presence = {"present": present, "confidence": confidence}

    def update_activity(self, activity: str, confidence: float) -> None:
        """Update activity recognition result.

        Args:
            activity: Recognized activity name.
            confidence: Recognition confidence.
        """
        self._activity = {"activity": activity, "confidence": confidence}

    def update_zones(self, zones: Dict[str, Any]) -> None:
        """Update zone monitoring data.

        Args:
            zones: Zone status dictionary.
        """
        self._zones = zones

    def update_alerts(self, alerts: List[Dict[str, Any]]) -> None:
        """Update alert notifications.

        Args:
            alerts: List of recent alerts.
        """
        self._alerts = alerts[-5:]  # Keep last 5

    def update_stats(self, stats: Dict[str, Any]) -> None:
        """Update statistics panel.

        Args:
            stats: Statistics dictionary.
        """
        self._stats = stats

    def render(self) -> None:
        """Render the full dashboard to stdout."""
        now = time.time()
        if now - self._last_refresh < self._refresh_rate:
            return
        self._last_refresh = now

        # Clear screen (platform-specific)
        if os.name == "nt":
            os.system("cls")
        else:
            # Use ANSI escape to clear screen
            sys.stdout.write("\033[2J\033[H")

        lines: List[str] = []
        w = 70  # Dashboard width

        # Title bar
        lines.append("=" * w)
        title = " SpaceSense - WiFi Spatial Intelligence Dashboard "
        title = title.center(w)
        lines.append(title)
        lines.append("=" * w)
        lines.append("")

        # Status bar
        status = "PAUSED" if self._paused else "RUNNING"
        elapsed = format_duration(now - self._start_time)
        status_line = (
            f" Status: {Color.bold(status)}  |  "
            f"Samples: {self._sample_count}  |  "
            f"Sensitivity: {self._sensitivity:.1f}  |  "
            f"Elapsed: {elapsed}  |  "
            f"[p]ause [q]uit [+/-]sensitivity"
        )
        lines.append(status_line)
        lines.append("-" * w)

        # Signal waveform panel
        lines.append("")
        lines.append(Color.bold(" [ SIGNAL WAVEFORM ]"))
        lines.append("-" * w)
        if self._signal_data:
            waveform = create_waveform(
                self._signal_data, width=w, height=8,
                min_val=-80, max_val=-30,
            )
            for row in waveform:
                lines.append(f"  {row}")
            lines.append(f"  {'-30 dBm':<20}{'':>20}{'-80 dBm':>20}")
        else:
            lines.append("  No signal data")
        lines.append("")

        # Presence and Activity panels (side by side)
        lines.append(Color.bold(" [ PRESENCE DETECTION ]") + "  |  " + Color.bold(" [ ACTIVITY RECOGNITION ]"))
        lines.append("-" * w)

        # Presence
        if self._presence["present"]:
            pres_text = Color.green(" DETECTED ")
            pres_icon = "[+]"
        else:
            pres_text = Color.dim(" ABSENT   ")
            pres_icon = "[-]"
        pres_line = (
            f"  {pres_icon} Status: {pres_text}  "
            f"Confidence: {self._presence['confidence']:.2%}"
        )
        lines.append(pres_line)

        # Activity
        act = self._activity["activity"]
        act_conf = self._activity["confidence"]
        act_line = f"  Activity: {Color.cyan(act.upper()):<15} Confidence: {act_conf:.2%}"
        lines.append(act_line)
        lines.append("")

        # Zone monitoring panel
        if self._zones:
            lines.append(Color.bold(" [ ZONE MONITORING ]"))
            lines.append("-" * w)
            for zone_name, zone_info in self._zones.items():
                if isinstance(zone_info, dict):
                    present = zone_info.get("present", False)
                    activity = zone_info.get("activity", "?")
                    dwell = zone_info.get("dwell_time", 0)
                    status_str = Color.green("OCCUPIED") if present else Color.dim("EMPTY")
                    lines.append(
                        f"  {zone_name:<15} {status_str:<12} "
                        f"Activity: {activity:<12} Dwell: {format_duration(dwell)}"
                    )

            # Heatmap
            heatmap_data = []
            zone_values = []
            for zone_info in self._zones.values():
                if isinstance(zone_info, dict):
                    zone_values.append(zone_info.get("confidence", 0.0))
            if zone_values:
                cols = max(1, int(len(zone_values) ** 0.5))
                while len(zone_values) % cols != 0:
                    zone_values.append(0.0)
                rows_count = len(zone_values) // cols
                heatmap_data = [
                    zone_values[r * cols : (r + 1) * cols]
                    for r in range(rows_count)
                ]
                if heatmap_data:
                    lines.append("")
                    lines.append("  Heatmap (confidence):")
                    hm = create_heatmap(heatmap_data, width=cols, height=rows_count)
                    for row in hm:
                        lines.append(f"    {row}")
            lines.append("")

        # Alert panel
        lines.append(Color.bold(" [ ALERTS ]"))
        lines.append("-" * w)
        if self._alerts:
            for alert in self._alerts[-5:]:
                level = alert.get("level", "info")
                msg = alert.get("message", "")
                if level == "critical":
                    lines.append(f"  {Color.red('[CRIT]')} {msg}")
                elif level == "warning":
                    lines.append(f"  {Color.yellow('[WARN]')} {msg}")
                else:
                    lines.append(f"  {Color.blue('[INFO]')} {msg}")
        else:
            lines.append("  No alerts")
        lines.append("")

        # Statistics panel
        if self._stats:
            lines.append(Color.bold(" [ STATISTICS ]"))
            lines.append("-" * w)
            for key, value in self._stats.items():
                if isinstance(value, float):
                    lines.append(f"  {key:<25} {value:>10.4f}")
                else:
                    lines.append(f"  {key:<25} {str(value):>10}")
        lines.append("")
        lines.append("=" * w)

        # Render all lines
        output = "\n".join(lines)
        sys.stdout.write(output)
        sys.stdout.flush()


class CursesDashboard:
    """Curses-based real-time TUI dashboard for SpaceSense.

    Provides a rich terminal interface with multiple panels, keyboard
    interaction, and color support.

    Falls back to TextDashboard if curses is not available.

    Example::

        >>> dash = CursesDashboard()
        >>> dash.run(lambda: None)  # Run with data update callback
    """

    def __init__(
        self,
        refresh_rate_ms: int = 500,
        waveform_width: int = 60,
        waveform_height: int = 8,
        heatmap_size: int = 8,
    ) -> None:
        """Initialize the CursesDashboard.

        Args:
            refresh_rate_ms: Dashboard refresh interval in milliseconds.
            waveform_width: Width of the signal waveform panel.
            waveform_height: Height of the signal waveform panel.
            heatmap_size: Size of the zone heatmap.
        """
        self._refresh_rate = refresh_rate_ms / 1000.0
        self._waveform_width = waveform_width
        self._waveform_height = waveform_height
        self._heatmap_size = heatmap_size

        self._paused = False
        self._sensitivity = 1.0
        self._show_help = False
        self._running = True
        self._sample_count = 0
        self._start_time = time.time()

        self._signal_data: List[float] = []
        self._presence: Dict[str, Any] = {"present": False, "confidence": 0.0}
        self._activity: Dict[str, Any] = {"activity": "unknown", "confidence": 0.0}
        self._zones: Dict[str, Any] = {}
        self._alerts: List[Dict[str, Any]] = []
        self._stats: Dict[str, Any] = {}
        self._update_callback: Optional[Callable[[], None]] = None

        # Try to import curses
        self._curses_available = False
        self._curses = None
        try:
            import curses
            self._curses = curses
            self._curses_available = True
        except ImportError:
            self._curses_available = False

    @property
    def curses_available(self) -> bool:
        """Check if curses is available."""
        return self._curses_available

    def update_signal(self, data: List[float]) -> None:
        """Update signal waveform data.

        Args:
            data: Recent signal values.
        """
        self._signal_data = data[-self._waveform_width:]

    def update_presence(self, present: bool, confidence: float) -> None:
        """Update presence detection status.

        Args:
            present: Whether presence is detected.
            confidence: Detection confidence.
        """
        self._presence = {"present": present, "confidence": confidence}

    def update_activity(self, activity: str, confidence: float) -> None:
        """Update activity recognition result.

        Args:
            activity: Recognized activity name.
            confidence: Recognition confidence.
        """
        self._activity = {"activity": activity, "confidence": confidence}

    def update_zones(self, zones: Dict[str, Any]) -> None:
        """Update zone monitoring data.

        Args:
            zones: Zone status dictionary.
        """
        self._zones = zones

    def update_alerts(self, alerts: List[Dict[str, Any]]) -> None:
        """Update alert notifications.

        Args:
            alerts: List of recent alerts.
        """
        self._alerts = alerts[-5:]

    def update_stats(self, stats: Dict[str, Any]) -> None:
        """Update statistics panel.

        Args:
            stats: Statistics dictionary.
        """
        self._stats = stats

    def run(self, update_callback: Callable[[], None]) -> None:
        """Run the dashboard main loop.

        Args:
            update_callback: Function called on each update cycle to
                             refresh data from sensors/processors.
        """
        self._update_callback = update_callback

        if not self._curses_available:
            self._run_text_mode()
        else:
            self._run_curses_mode()

    def _run_text_mode(self) -> None:
        """Run dashboard in plain text mode (fallback)."""
        text_dash = TextDashboard(refresh_rate=self._refresh_rate)

        print("SpaceSense Dashboard (text mode - curses not available)")
        print("Controls: [p] pause, [q] quit, [+/-] sensitivity, [r] reset")
        print("Press Enter to start...")
        try:
            input()
        except (EOFError, KeyboardInterrupt):
            return

        while self._running:
            try:
                # Check for keyboard input (non-blocking on Unix)
                if os.name != "nt":
                    import select
                    if select.select([sys.stdin], [], [], 0)[0]:
                        key = sys.stdin.read(1)
                        self._handle_key(key)

                if not self._paused and self._update_callback:
                    self._update_callback()
                    self._sample_count += 1

                # Sync state to text dashboard
                text_dash._signal_data = self._signal_data
                text_dash._presence = self._presence
                text_dash._activity = self._activity
                text_dash._zones = self._zones
                text_dash._alerts = self._alerts
                text_dash._stats = self._stats
                text_dash._sample_count = self._sample_count
                text_dash._sensitivity = self._sensitivity
                text_dash._paused = self._paused
                text_dash._start_time = self._start_time
                text_dash.render()

                time.sleep(self._refresh_rate)

            except KeyboardInterrupt:
                break

        print("\nDashboard stopped.")

    def _run_curses_mode(self) -> None:
        """Run dashboard in curses mode."""
        curses = self._curses
        assert curses is not None

        def main_loop(stdscr: Any) -> None:
            """Inner curses main loop."""
            curses.curs_set(0)  # Hide cursor
            stdscr.nodelay(True)  # Non-blocking input
            stdscr.timeout(int(self._refresh_rate * 1000))

            # Initialize colors
            if curses.has_colors():
                curses.start_color()
                curses.init_pair(1, curses.COLOR_GREEN, curses.COLOR_BLACK)
                curses.init_pair(2, curses.COLOR_RED, curses.COLOR_BLACK)
                curses.init_pair(3, curses.COLOR_YELLOW, curses.COLOR_BLACK)
                curses.init_pair(4, curses.COLOR_CYAN, curses.COLOR_BLACK)
                curses.init_pair(5, curses.COLOR_MAGENTA, curses.COLOR_BLACK)
                curses.init_pair(6, curses.COLOR_BLUE, curses.COLOR_BLACK)
                curses.init_pair(7, curses.COLOR_WHITE, curses.COLOR_BLACK)

            while self._running:
                # Handle input
                try:
                    key = stdscr.getch()
                    if key != -1:
                        self._handle_key(chr(key) if 32 <= key <= 126 else "")
                except Exception:
                    pass

                # Update data
                if not self._paused and self._update_callback:
                    self._update_callback()
                    self._sample_count += 1

                # Render
                self._render_curses(stdscr)

        try:
            curses.wrapper(main_loop)
        except Exception as e:
            # Fallback to text mode on curses error
            print(f"Curses error: {e}, falling back to text mode.")
            self._run_text_mode()

    def _handle_key(self, key: str) -> None:
        """Handle keyboard input.

        Args:
            key: Pressed key character.
        """
        if key.lower() == "q":
            self._running = False
        elif key.lower() == "p":
            self._paused = not self._paused
        elif key in ("+", "="):
            self._sensitivity = min(10.0, self._sensitivity + 0.1)
        elif key == "-":
            self._sensitivity = max(0.1, self._sensitivity - 0.1)
        elif key.lower() == "r":
            self._sample_count = 0
            self._start_time = time.time()
            self._signal_data.clear()
            self._alerts.clear()
        elif key.lower() == "h":
            self._show_help = not self._show_help

    def _render_curses(self, stdscr: Any) -> None:
        """Render all dashboard panels using curses.

        Args:
            stdscr: Curses standard screen object.
        """
        curses = self._curses
        assert curses is not None

        stdscr.clear()
        max_y, max_x = stdscr.getmaxyx()
        if max_y < 20 or max_x < 60:
            stdscr.addstr(0, 0, "Terminal too small. Resize to at least 60x20.")
            stdscr.refresh()
            return

        y = 0

        # Title bar
        title = " SpaceSense - WiFi Spatial Intelligence "
        title_x = max(0, (max_x - len(title)) // 2)
        if curses.has_colors():
            stdscr.addstr(y, title_x, title, curses.color_pair(4) | curses.A_BOLD)
        else:
            stdscr.addstr(y, title_x, title)
        y += 1

        # Separator
        stdscr.addstr(y, 0, "=" * max_x)
        y += 1

        # Status bar
        status = "PAUSED" if self._paused else "RUNNING"
        elapsed = format_duration(time.time() - self._start_time)
        status_text = (
            f" Status: {status}  |  Samples: {self._sample_count}  |  "
            f"Sensitivity: {self._sensitivity:.1f}  |  Elapsed: {elapsed}"
        )
        stdscr.addstr(y, 0, status_text[:max_x])
        y += 1

        # Controls hint
        controls = " [p]ause [q]uit [+/-]sens [r]eset [h]elp"
        stdscr.addstr(y, 0, controls[:max_x])
        y += 1
        stdscr.addstr(y, 0, "-" * max_x)
        y += 1

        # Signal waveform panel
        wf_width = min(self._waveform_width, max_x - 4)
        wf_height = min(self._waveform_height, max_y - y - 12)
        if wf_height < 3:
            wf_height = 3

        if curses.has_colors():
            stdscr.addstr(y, 0, " SIGNAL WAVEFORM", curses.color_pair(4) | curses.A_BOLD)
        else:
            stdscr.addstr(y, 0, " SIGNAL WAVEFORM")
        y += 1

        if self._signal_data:
            waveform = create_waveform(
                self._signal_data, width=wf_width, height=wf_height,
                min_val=-80, max_val=-30,
            )
            for row in waveform:
                if y < max_y - 1:
                    stdscr.addstr(y, 2, row[:max_x - 2])
                    y += 1
        else:
            stdscr.addstr(y, 2, "No signal data")
            y += 1

        y += 1

        # Presence and Activity (two columns)
        if y < max_y - 4:
            # Presence
            pres_status = "DETECTED" if self._presence["present"] else "ABSENT"
            pres_conf = f"{self._presence['confidence']:.2%}"

            if curses.has_colors():
                color = curses.color_pair(1) if self._presence["present"] else curses.A_DIM
                stdscr.addstr(y, 0, f" PRESENCE: ", curses.A_BOLD)
                stdscr.addstr(y, 10, f" {pres_status} ", color)
                stdscr.addstr(y, 22, f"Confidence: {pres_conf}")
            else:
                stdscr.addstr(y, 0, f" PRESENCE: {pres_status}  Confidence: {pres_conf}")

            # Activity on same line
            act = self._activity["activity"].upper()
            act_conf = f"{self._activity['confidence']:.2%}"
            act_text = f"ACTIVITY: {act}  Confidence: {act_conf}"
            act_x = max_x - len(act_text) - 2
            if act_x > 40:
                if curses.has_colors():
                    stdscr.addstr(y, act_x, act_text, curses.color_pair(5))
                else:
                    stdscr.addstr(y, act_x, act_text)

            y += 1
            stdscr.addstr(y, 0, "-" * max_x)
            y += 1

        # Zone monitoring
        if self._zones and y < max_y - 4:
            if curses.has_colors():
                stdscr.addstr(y, 0, " ZONE MONITORING", curses.color_pair(4) | curses.A_BOLD)
            else:
                stdscr.addstr(y, 0, " ZONE MONITORING")
            y += 1

            for zone_name, zone_info in self._zones.items():
                if y >= max_y - 4:
                    break
                if isinstance(zone_info, dict):
                    present = zone_info.get("present", False)
                    activity = zone_info.get("activity", "?")
                    dwell = zone_info.get("dwell_time", 0)
                    status_str = "OCCUPIED" if present else "EMPTY"
                    line = f"  {zone_name:<12} {status_str:<10} {activity:<12} {format_duration(dwell)}"
                    stdscr.addstr(y, 0, line[:max_x])
                    y += 1

            # Heatmap
            zone_values = []
            for zone_info in self._zones.values():
                if isinstance(zone_info, dict):
                    zone_values.append(zone_info.get("confidence", 0.0))
            if zone_values and y < max_y - 3:
                cols = max(1, min(len(zone_values), self._heatmap_size))
                while len(zone_values) % cols != 0:
                    zone_values.append(0.0)
                rows_count = len(zone_values) // cols
                hm_data = [
                    zone_values[r * cols : (r + 1) * cols]
                    for r in range(rows_count)
                ]
                hm = create_heatmap(hm_data, width=cols, height=rows_count)
                for row in hm:
                    if y < max_y - 1:
                        stdscr.addstr(y, 4, row)
                        y += 1

            y += 1

        # Alerts panel
        if y < max_y - 3:
            if curses.has_colors():
                stdscr.addstr(y, 0, " ALERTS", curses.color_pair(3) | curses.A_BOLD)
            else:
                stdscr.addstr(y, 0, " ALERTS")
            y += 1

            if self._alerts:
                for alert in self._alerts[-3:]:
                    if y >= max_y - 1:
                        break
                    level = alert.get("level", "info")
                    msg = alert.get("message", "")[:max_x - 12]
                    if curses.has_colors():
                        if level == "critical":
                            stdscr.addstr(y, 2, f"[CRIT] {msg}", curses.color_pair(2))
                        elif level == "warning":
                            stdscr.addstr(y, 2, f"[WARN] {msg}", curses.color_pair(3))
                        else:
                            stdscr.addstr(y, 2, f"[INFO] {msg}", curses.color_pair(6))
                    else:
                        stdscr.addstr(y, 2, f"[{level.upper()[:4]}] {msg}")
                    y += 1
            else:
                stdscr.addstr(y, 2, "No alerts")
                y += 1

        # Help overlay
        if self._show_help:
            help_lines = [
                " Keyboard Controls:",
                "   [q] Quit    [p] Pause/Resume",
                "   [+] Increase sensitivity  [-] Decrease",
                "   [r] Reset statistics  [h] Toggle help",
            ]
            help_y = max(0, max_y - len(help_lines) - 2)
            stdscr.addstr(help_y, 0, "-" * max_x)
            for line in help_lines:
                help_y += 1
                if help_y < max_y:
                    stdscr.addstr(help_y, 2, line)

        stdscr.refresh()


def create_dashboard(
    refresh_rate_ms: int = 500,
    waveform_width: int = 60,
    waveform_height: int = 8,
    heatmap_size: int = 8,
) -> CursesDashboard:
    """Factory function to create the appropriate dashboard type.

    Creates a CursesDashboard if curses is available, which will
    automatically fall back to TextDashboard when run.

    Args:
        refresh_rate_ms: Refresh interval in milliseconds.
        waveform_width: Width of the signal waveform.
        waveform_height: Height of the signal waveform.
        heatmap_size: Size of the zone heatmap.

    Returns:
        A CursesDashboard instance.
    """
    return CursesDashboard(
        refresh_rate_ms=refresh_rate_ms,
        waveform_width=waveform_width,
        waveform_height=waveform_height,
        heatmap_size=heatmap_size,
    )

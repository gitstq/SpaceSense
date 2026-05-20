"""
Utility functions for SpaceSense.

Provides time formatting, mathematical helpers, ANSI color output,
and progress bar utilities using only the Python standard library.
"""

import math
import os
import sys
import time
from datetime import datetime, timedelta
from typing import List, Optional, Tuple


# ---------------------------------------------------------------------------
# ANSI Color Output
# ---------------------------------------------------------------------------

class Color:
    """ANSI color codes for terminal output.

    Provides color constants and helper methods for colored terminal text.
    Colors automatically disable on Windows or when NO_COLOR env var is set.

    Example::

        >>> print(Color.red("Error!"))
        >>> print(Color.bold(Color.green("Success!")))
    """

    # ANSI escape codes
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    UNDERLINE = "\033[4m"
    BLINK = "\033[5m"
    REVERSE = "\033[7m"

    BLACK = "\033[30m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    WHITE = "\033[37m"

    BG_BLACK = "\033[40m"
    BG_RED = "\033[41m"
    BG_GREEN = "\033[42m"
    BG_YELLOW = "\033[43m"
    BG_BLUE = "\033[44m"
    BG_MAGENTA = "\033[45m"
    BG_CYAN = "\033[46m"
    BG_WHITE = "\033[47m"

    _enabled: bool = True

    @classmethod
    def disable(cls) -> None:
        """Disable colored output."""
        cls._enabled = False

    @classmethod
    def enable(cls) -> None:
        """Enable colored output."""
        cls._enabled = True

    @classmethod
    def _wrap(cls, code: str, text: str) -> str:
        """Wrap text with ANSI escape codes if enabled.

        Args:
            code: The ANSI escape code.
            text: The text to colorize.

        Returns:
            Colorized text if enabled, plain text otherwise.
        """
        if cls._enabled and sys.stdout.isatty():
            return f"{code}{text}{cls.RESET}"
        return text

    @classmethod
    def red(cls, text: str) -> str:
        """Return red-colored text."""
        return cls._wrap(cls.RED, text)

    @classmethod
    def green(cls, text: str) -> str:
        """Return green-colored text."""
        return cls._wrap(cls.GREEN, text)

    @classmethod
    def yellow(cls, text: str) -> str:
        """Return yellow-colored text."""
        return cls._wrap(cls.YELLOW, text)

    @classmethod
    def blue(cls, text: str) -> str:
        """Return blue-colored text."""
        return cls._wrap(cls.BLUE, text)

    @classmethod
    def magenta(cls, text: str) -> str:
        """Return magenta-colored text."""
        return cls._wrap(cls.MAGENTA, text)

    @classmethod
    def cyan(cls, text: str) -> str:
        """Return cyan-colored text."""
        return cls._wrap(cls.CYAN, text)

    @classmethod
    def bold(cls, text: str) -> str:
        """Return bold text."""
        return cls._wrap(cls.BOLD, text)

    @classmethod
    def dim(cls, text: str) -> str:
        """Return dimmed text."""
        return cls._wrap(cls.DIM, text)


# Disable colors on Windows or when NO_COLOR is set
if os.name == "nt" or os.environ.get("NO_COLOR"):
    Color.disable()


# ---------------------------------------------------------------------------
# Time Formatting
# ---------------------------------------------------------------------------

def format_timestamp(ts: Optional[float] = None, fmt: str = "%Y-%m-%d %H:%M:%S") -> str:
    """Format a Unix timestamp as a human-readable string.

    Args:
        ts: Unix timestamp (seconds since epoch). Uses current time if None.
        fmt: strftime format string.

    Returns:
        Formatted timestamp string.
    """
    if ts is None:
        dt = datetime.now()
    else:
        dt = datetime.fromtimestamp(ts)
    return dt.strftime(fmt)


def format_duration(seconds: float) -> str:
    """Format a duration in seconds as a human-readable string.

    Args:
        seconds: Duration in seconds.

    Returns:
        Formatted duration string (e.g., "1h 23m 45s", "5m 30s", "45s").

    Example::

        >>> format_duration(3661)
        '1h 1m 1s'
        >>> format_duration(90)
        '1m 30s'
        >>> format_duration(15)
        '15s'
    """
    if seconds < 0:
        return "0s"
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    parts: List[str] = []
    if hours > 0:
        parts.append(f"{hours}h")
    if minutes > 0:
        parts.append(f"{minutes}m")
    parts.append(f"{secs}s")
    return " ".join(parts)


def format_bytes(size: int) -> str:
    """Format a byte count as a human-readable string.

    Args:
        size: Size in bytes.

    Returns:
        Formatted size string (e.g., "1.23 KB", "4.56 MB").

    Example::

        >>> format_bytes(1536)
        '1.50 KB'
    """
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(size) < 1024.0:
            return f"{size:.2f} {unit}"
        size /= 1024.0
    return f"{size:.2f} PB"


# ---------------------------------------------------------------------------
# Mathematical Helpers
# ---------------------------------------------------------------------------

def clamp(value: float, min_val: float, max_val: float) -> float:
    """Clamp a value between a minimum and maximum.

    Args:
        value: The value to clamp.
        min_val: Minimum allowed value.
        max_val: Maximum allowed value.

    Returns:
        The clamped value.
    """
    return max(min_val, min(value, max_val))


def map_range(
    value: float,
    in_min: float,
    in_max: float,
    out_min: float,
    out_max: float,
) -> float:
    """Map a value from one range to another.

    Args:
        value: The input value.
        in_min: Input range minimum.
        in_max: Input range maximum.
        out_min: Output range minimum.
        out_max: Output range maximum.

    Returns:
        The mapped value.

    Example::

        >>> map_range(50, 0, 100, 0, 1)
        0.5
    """
    if in_max == in_min:
        return out_min
    return out_min + (value - in_min) * (out_max - out_min) / (in_max - in_min)


def moving_average(data: List[float], window: int) -> List[float]:
    """Calculate the simple moving average of a data series.

    Args:
        data: Input data series.
        window: Window size for the moving average.

    Returns:
        List of moving average values. Length is len(data) - window + 1.
    """
    if window <= 0 or len(data) < window:
        return []
    result: List[float] = []
    window_sum = sum(data[:window])
    result.append(window_sum / window)
    for i in range(window, len(data)):
        window_sum += data[i] - data[i - window]
        result.append(window_sum / window)
    return result


def linear_interpolate(x: float, x0: float, y0: float, x1: float, y1: float) -> float:
    """Perform linear interpolation between two points.

    Args:
        x: The x value to interpolate at.
        x0: X coordinate of the first point.
        y0: Y coordinate of the first point.
        x1: X coordinate of the second point.
        y1: Y coordinate of the second point.

    Returns:
        The interpolated y value.
    """
    if x1 == x0:
        return y0
    return y0 + (x - x0) * (y1 - y0) / (x1 - x0)


def gaussian(x: float, mu: float = 0.0, sigma: float = 1.0) -> float:
    """Calculate the Gaussian function value.

    Args:
        x: Input value.
        mu: Mean of the distribution.
        sigma: Standard deviation of the distribution.

    Returns:
        Gaussian function value at x.
    """
    return math.exp(-0.5 * ((x - mu) / sigma) ** 2)


def normalize_list(data: List[float]) -> List[float]:
    """Normalize a list of values to the [0, 1] range.

    Args:
        data: Input data list.

    Returns:
        Normalized list of values.
    """
    if not data:
        return []
    min_val = min(data)
    max_val = max(data)
    if max_val == min_val:
        return [0.5] * len(data)
    return [(v - min_val) / (max_val - min_val) for v in data]


# ---------------------------------------------------------------------------
# Progress Bar
# ---------------------------------------------------------------------------

class ProgressBar:
    """A simple terminal progress bar.

    Displays a progress bar with percentage, elapsed time, and ETA.

    Example::

        >>> pb = ProgressBar(total=100, description="Processing")
        >>> for i in range(100):
        ...     pb.update(i + 1)
        >>> pb.finish()
    """

    def __init__(
        self,
        total: int,
        description: str = "",
        bar_width: int = 40,
        fill_char: str = "=",
        empty_char: str = "-",
    ) -> None:
        """Initialize the progress bar.

        Args:
            total: Total number of items.
            description: Description text to display before the bar.
            bar_width: Width of the progress bar in characters.
            fill_char: Character used for the filled portion.
            empty_char: Character used for the empty portion.
        """
        self.total = total
        self.description = description
        self.bar_width = bar_width
        self.fill_char = fill_char
        self.empty_char = empty_char
        self.current = 0
        self.start_time = time.time()

    def update(self, current: int) -> None:
        """Update the progress bar to the current position.

        Args:
            current: Current progress value.
        """
        self.current = min(current, self.total)
        self._render()

    def _render(self) -> None:
        """Render the progress bar to stderr."""
        if self.total == 0:
            return
        progress = self.current / self.total
        filled = int(self.bar_width * progress)
        bar = self.fill_char * filled + self.empty_char * (self.bar_width - filled)
        percent = progress * 100

        elapsed = time.time() - self.start_time
        if self.current > 0:
            eta = elapsed / self.current * (self.total - self.current)
            eta_str = format_duration(eta)
        else:
            eta_str = "--"

        elapsed_str = format_duration(elapsed)

        desc = f"{self.description} " if self.description else ""
        line = (
            f"\r{desc}[{bar}] {percent:5.1f}% "
            f"({self.current}/{self.total}) "
            f"[{elapsed_str}<{eta_str}]"
        )
        sys.stderr.write(line)
        sys.stderr.flush()

    def finish(self) -> None:
        """Complete the progress bar and print a newline."""
        self.update(self.total)
        sys.stderr.write("\n")
        sys.stderr.flush()


# ---------------------------------------------------------------------------
# ASCII Art Helpers
# ---------------------------------------------------------------------------

def create_waveform(
    data: List[float],
    width: int = 60,
    height: int = 10,
    min_val: Optional[float] = None,
    max_val: Optional[float] = None,
) -> List[str]:
    """Create an ASCII art waveform from data values.

    Args:
        data: Input data values.
        width: Width of the waveform in characters.
        height: Height of the waveform in rows.
        min_val: Minimum value for scaling. Auto-detected if None.
        max_val: Maximum value for scaling. Auto-detected if None.

    Returns:
        List of strings, each representing one row of the waveform.
    """
    if not data:
        return [" " * width] * height

    data_min = min_val if min_val is not None else min(data)
    data_max = max_val if max_val is not None else max(data)

    if data_max == data_min:
        mid = height // 2
        return [
            (" " * width) if i != mid else ("-" * width)
            for i in range(height)
        ]

    # Resample data to fit width
    if len(data) > width:
        step = len(data) / width
        resampled = [
            data[int(i * step)] for i in range(width)
        ]
    else:
        resampled = list(data) + [data[-1]] * (width - len(data))

    # Build the waveform grid
    grid = [[" "] * width for _ in range(height)]

    for x, val in enumerate(resampled):
        y = int(map_range(val, data_min, data_max, height - 1, 0))
        y = clamp(y, 0, height - 1)
        grid[y][x] = "*"

    # Add axis line at bottom
    for x in range(width):
        if grid[height - 1][x] == " ":
            grid[height - 1][x] = "_"

    return ["".join(row) for row in grid]


def create_heatmap(
    data: List[List[float]],
    width: int = 8,
    height: int = 8,
) -> List[str]:
    """Create an ASCII art heatmap from 2D data.

    Uses characters of increasing density to represent values.

    Args:
        data: 2D list of float values (0.0 to 1.0).
        width: Display width (pads or truncates columns).
        height: Display height (pads or truncates rows).

    Returns:
        List of strings, each representing one row of the heatmap.
    """
    # Density characters from low to high
    chars = " .:-=+*#%@"

    if not data:
        return [" " * width] * height

    rows = min(len(data), height)
    cols = min(len(data[0]) if data else 0, width)

    result: List[str] = []
    for r in range(rows):
        row_str = ""
        for c in range(cols):
            val = clamp(data[r][c], 0.0, 1.0)
            idx = int(val * (len(chars) - 1))
            row_str += chars[idx]
        # Pad if needed
        row_str += " " * (width - len(row_str))
        result.append(row_str)

    # Pad rows if needed
    while len(result) < height:
        result.append(" " * width)

    return result

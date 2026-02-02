"""
Get the focused/foreground window bounds (left, top, width, height) per platform.

Used for capturing only the selected window instead of the full screen.
"""

import platform
import subprocess


def get_active_window_rect() -> tuple[int, int, int, int] | None:
    """
    Get the bounding rectangle of the currently focused window.

    Returns:
        (left, top, width, height) in screen coordinates, or None if unavailable.
    """
    system = platform.system()
    if system == "Windows":
        return _get_active_window_rect_windows()
    if system == "Darwin":
        return _get_active_window_rect_macos()
    if system == "Linux":
        return _get_active_window_rect_linux()
    return None


def _get_active_window_rect_windows() -> tuple[int, int, int, int] | None:
    """Windows: use ctypes and user32.GetForegroundWindow / GetWindowRect."""
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32  # type: ignore[attr-defined]
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return None
        rect = wintypes.RECT()
        if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return None
        left, top = rect.left, rect.top
        width = rect.right - rect.left
        height = rect.bottom - rect.top
        if width <= 0 or height <= 0:
            return None
        return (left, top, width, height)
    except Exception:
        return None


def _get_active_window_rect_macos() -> tuple[int, int, int, int] | None:
    """macOS: use osascript to get front window bounds (left, top, right, bottom)."""
    try:
        script = """
        tell application "System Events"
            set frontApp to first process whose frontmost is true
            tell frontApp
                if (count of windows) > 0 then
                    set w to front window
                    set b to bounds of w
                    return (item 1 of b) & "," & (item 2 of b) & "," & (item 3 of b) & "," & (item 4 of b)
                end if
            end tell
        end tell
        """
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            timeout=2,
        )
        if result.returncode != 0 or not result.stdout.strip():
            return None
        parts = result.stdout.strip().split(",")
        if len(parts) != 4:
            return None
        left, top, right, bottom = (int(p.strip()) for p in parts)
        width = right - left
        height = bottom - top
        if width <= 0 or height <= 0:
            return None
        return (left, top, width, height)
    except Exception:
        return None


def _get_active_window_rect_linux() -> tuple[int, int, int, int] | None:
    """Linux: use xdotool to get active window geometry (if available)."""
    try:
        wid = subprocess.run(
            ["xdotool", "getactivewindow"],
            capture_output=True,
            text=True,
            timeout=1,
        )
        if wid.returncode != 0 or not wid.stdout.strip():
            return None
        window_id = wid.stdout.strip()
        geom = subprocess.run(
            ["xdotool", "getwindowgeometry", window_id],
            capture_output=True,
            text=True,
            timeout=1,
        )
        if geom.returncode != 0:
            return None
        # Output e.g. "Window 12345678\n  Position: 100,200 (screen: 0)\n  Geometry: 800x600"
        position = None
        geometry = None
        for line in geom.stdout.splitlines():
            line = line.strip()
            if line.startswith("Position:"):
                # "Position: 100,200 (screen: 0)"
                part = line.split(":", 1)[1].strip().split("(")[0].strip()
                position = tuple(int(x) for x in part.split(","))
            elif line.startswith("Geometry:"):
                part = line.split(":", 1)[1].strip()
                geometry = tuple(int(x) for x in part.split("x"))
        if position is None or geometry is None or len(position) != 2 or len(geometry) != 2:
            return None
        left, top = position
        width, height = geometry
        if width <= 0 or height <= 0:
            return None
        return (left, top, width, height)
    except Exception:
        return None


def is_focused_window_capture_available() -> bool:
    """Return True if focused-window capture is supported on this platform."""
    return platform.system() in ("Windows", "Darwin", "Linux")

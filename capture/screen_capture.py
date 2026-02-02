"""
Screen capture module using mss for fast screen grabbing.

This module provides efficient screen capture functionality with configurable
capture intervals and frame rate control. Supports full screen or focused window only.
"""

import time
import numpy as np
import mss
import mss.tools

from .active_window import get_active_window_rect


class ScreenCapture:
    """
    High-performance screen capture using mss library.
    
    Capture mode:
    - "full_screen": capture the primary monitor (default).
    - "focused_window": capture only the currently selected/foreground window.
    
    Example:
        >>> capture = ScreenCapture(capture_mode="focused_window")
        >>> frame = capture.capture_frame()
        >>> if frame is not None:
        ...     print(f"Captured frame: {frame.shape}")
    """
    
    def __init__(self, monitor: int | None = None, capture_mode: str = "focused_window"):
        """
        Initialize screen capture.
        
        Args:
            monitor: Monitor number for full_screen mode (None = primary monitor).
            capture_mode: "full_screen" or "focused_window" (default: focused_window).
        """
        self.sct = mss.mss()
        self.monitor = monitor if monitor is not None else self.sct.monitors[1]
        self.capture_mode = capture_mode if capture_mode in ("full_screen", "focused_window") else "full_screen"
        self._last_capture_time = 0.0
        
    def capture_frame(self) -> np.ndarray | None:
        """
        Capture a single frame from the screen or the focused window.
        
        Returns:
            NumPy array of shape (height, width, 4) representing RGBA image,
            or None if capture failed.
        """
        try:
            if self.capture_mode == "focused_window":
                rect = get_active_window_rect()
                if rect is not None:
                    left, top, width, height = rect
                    region = {"left": left, "top": top, "width": width, "height": height}
                    screenshot = self.sct.grab(region)
                else:
                    # Fall back to full screen if active window unavailable
                    screenshot = self.sct.grab(self.monitor)
            else:
                screenshot = self.sct.grab(self.monitor)
            # Convert to numpy array (BGRA format)
            frame = np.array(screenshot)
            # Convert BGRA to RGBA
            frame = frame[:, :, [2, 1, 0, 3]]
            return frame
        except Exception as e:
            print(f"Error capturing frame: {e}")
            return None
    
    def capture_with_timing(self, min_interval: float = 0.5) -> tuple[np.ndarray, float] | None:
        """
        Capture frame with timing control to maintain minimum interval.
        
        Args:
            min_interval: Minimum time between captures in seconds (default: 0.5)
            
        Returns:
            Tuple of (frame, actual_interval) or None if capture failed
        """
        current_time = time.perf_counter()
        elapsed = current_time - self._last_capture_time
        
        if elapsed < min_interval:
            time.sleep(min_interval - elapsed)
        
        capture_start = time.perf_counter()
        frame = self.capture_frame()
        capture_end = time.perf_counter()
        
        if frame is not None:
            actual_interval = capture_start - self._last_capture_time if self._last_capture_time > 0 else min_interval
            self._last_capture_time = capture_end
            return frame, actual_interval
        
        return None
    
    def get_monitor_info(self) -> dict:
        """
        Get information about the monitor or capture region.
        
        Returns:
            Dictionary with width, height, left, top.
        """
        if self.capture_mode == "focused_window":
            rect = get_active_window_rect()
            if rect is not None:
                left, top, width, height = rect
                return {"left": left, "top": top, "width": width, "height": height}
        return {
            "width": self.monitor["width"],
            "height": self.monitor["height"],
            "left": self.monitor["left"],
            "top": self.monitor["top"],
        }
    
    def close(self):
        """Clean up resources."""
        if hasattr(self, 'sct'):
            self.sct.close()

"""
System tray icon and menu.
"""

from __future__ import annotations

import os
import sys
import threading
from typing import Callable

# On macOS, importing pystray/PIL can trigger __CFDataValidateRange assertion (Core Foundation).
# Do not import them at all on darwin unless tray is explicitly enabled via env.
_skip_tray_import = sys.platform == "darwin" and os.environ.get("GLAZIER_MACOS_TRAY") != "1"
if _skip_tray_import:
    _tray_imported = False
    TRAY_AVAILABLE = False
    pystray = None  # type: ignore[assignment]
    Image = None  # type: ignore[assignment]
    ImageDraw = None  # type: ignore[assignment]
    print("Info: System tray disabled on macOS to avoid CFData crash. Set GLAZIER_MACOS_TRAY=1 to enable.")
else:
    try:
        import pystray
        from PIL import Image, ImageDraw
        _tray_imported = True
        TRAY_AVAILABLE = True
    except ImportError:
        _tray_imported = False
        TRAY_AVAILABLE = False
        pystray = None  # type: ignore[assignment]
        Image = None  # type: ignore[assignment]
        ImageDraw = None  # type: ignore[assignment]
        print("Warning: pystray not available. System tray disabled.")


class SystemTray:
    """
    System tray icon with menu.
    
    Example:
        >>> tray = SystemTray()
        >>> tray.set_callbacks(on_start=start_func, on_stop=stop_func)
        >>> tray.start()
    """
    
    def __init__(self):
        """Initialize system tray."""
        self.icon = None
        self.running = False
        self.is_active = False
        self.is_paused = False
        
        # Callbacks
        self.on_start: Callable[..., object] | None = None
        self.on_stop: Callable[..., object] | None = None
        self.on_pause: Callable[..., object] | None = None
        self.on_resume: Callable[..., object] | None = None
        self.on_settings: Callable[..., object] | None = None
        self.on_exit: Callable[..., object] | None = None
        
        if TRAY_AVAILABLE:
            self._create_icon()
    
    def _create_icon(self):
        """Create system tray icon."""
        # Create a simple icon
        image = Image.new('RGB', (64, 64), color=(70, 130, 180))  # Steel blue
        draw = ImageDraw.Draw(image)
        
        # Draw a simple "T" for Translation
        draw.text((20, 15), "T", fill=(255, 255, 255))
        
        self.icon = pystray.Icon(
            "Screen Translator",
            image,
            "Screen Translator",
            self._create_menu()
        )
    
    def _create_menu(self):
        """Create menu items."""
        menu_items = []
        
        # Start/Stop toggle
        if self.is_active:
            menu_items.append(
                pystray.MenuItem("Stop Translation", self._on_stop_clicked)
            )
        else:
            menu_items.append(
                pystray.MenuItem("Start Translation", self._on_start_clicked)
            )
        
        menu_items.append(pystray.Menu.SEPARATOR)
        
        # Pause/Resume
        if self.is_paused:
            menu_items.append(
                pystray.MenuItem("Resume", self._on_resume_clicked)
            )
        else:
            menu_items.append(
                pystray.MenuItem("Pause", self._on_pause_clicked)
            )
        
        menu_items.append(pystray.Menu.SEPARATOR)
        
        # Settings
        menu_items.append(
            pystray.MenuItem("Settings", self._on_settings_clicked)
        )
        
        menu_items.append(pystray.Menu.SEPARATOR)
        
        # Exit
        menu_items.append(
            pystray.MenuItem("Exit", self._on_exit_clicked)
        )
        
        return pystray.Menu(*menu_items)
    
    def _on_start_clicked(self, icon, item):
        """Handle start menu click."""
        if self.on_start:
            self.on_start()
        self.is_active = True
        self._update_menu()
    
    def _on_stop_clicked(self, icon, item):
        """Handle stop menu click."""
        if self.on_stop:
            self.on_stop()
        self.is_active = False
        self._update_menu()
    
    def _on_pause_clicked(self, icon, item):
        """Handle pause menu click."""
        if self.on_pause:
            self.on_pause()
        self.is_paused = True
        self._update_menu()
    
    def _on_resume_clicked(self, icon, item):
        """Handle resume menu click."""
        if self.on_resume:
            self.on_resume()
        self.is_paused = False
        self._update_menu()
    
    def _on_settings_clicked(self, icon, item):
        """Handle settings menu click."""
        if self.on_settings:
            self.on_settings()
    
    def _on_exit_clicked(self, icon, item):
        """Handle exit menu click."""
        if self.on_exit:
            self.on_exit()
        self.stop()
    
    def _update_menu(self):
        """Update menu items."""
        if self.icon:
            self.icon.menu = self._create_menu()
    
    def set_callbacks(
        self,
        on_start: Callable[..., object] | None = None,
        on_stop: Callable[..., object] | None = None,
        on_pause: Callable[..., object] | None = None,
        on_resume: Callable[..., object] | None = None,
        on_settings: Callable[..., object] | None = None,
        on_exit: Callable[..., object] | None = None
    ):
        """Set callback functions."""
        self.on_start = on_start
        self.on_stop = on_stop
        self.on_pause = on_pause
        self.on_resume = on_resume
        self.on_settings = on_settings
        self.on_exit = on_exit
    
    def set_active(self, active: bool):
        """Set active state."""
        self.is_active = active
        if self.icon:
            self._update_menu()
    
    def set_paused(self, paused: bool):
        """Set paused state."""
        self.is_paused = paused
        if self.icon:
            self._update_menu()
    
    def start(self):
        """Start system tray icon."""
        if not TRAY_AVAILABLE:
            return
        
        if self.icon and not self.running:
            self.running = True
            # Run in separate thread
            threading.Thread(target=self.icon.run, daemon=True).start()
    
    def stop(self):
        """Stop system tray icon."""
        self.running = False
        if self.icon:
            self.icon.stop()

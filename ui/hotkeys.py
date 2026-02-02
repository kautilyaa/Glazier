"""
Global hotkey management.
"""

from __future__ import annotations

import os
import sys
import threading
from typing import Callable

# On macOS, importing 'keyboard' can trigger __CFDataValidateRange assertion or segfault.
# Skip it on darwin unless explicitly enabled via env.
_skip_keyboard_on_macos = sys.platform == "darwin" and os.environ.get("GLAZIER_MACOS_HOTKEYS") != "1"
if _skip_keyboard_on_macos:
    KEYBOARD_AVAILABLE = False
    keyboard = None  # type: ignore[assignment]
else:
    try:
        import keyboard
        KEYBOARD_AVAILABLE = True
    except ImportError:
        KEYBOARD_AVAILABLE = False
        keyboard = None  # type: ignore[assignment]
        print("Warning: keyboard library not available. Hotkeys disabled.")


class HotkeyManager:
    """
    Manages global hotkeys.
    
    Example:
        >>> hotkeys = HotkeyManager()
        >>> hotkeys.register_toggle("ctrl+shift+t", toggle_func)
        >>> hotkeys.start()
    """
    
    def __init__(self):
        """Initialize hotkey manager."""
        self.hotkeys: dict[str, dict] = {}
        self.running = False
        self.thread = None
        
        # Default hotkeys
        self.default_hotkeys = {
            'toggle': 'ctrl+shift+t',
            'pause': 'ctrl+shift+p',
            'cycle_language': 'ctrl+shift+l',
            'transparency_up': 'ctrl+shift+up',
            'transparency_down': 'ctrl+shift+down',
        }
    
    def register(
        self,
        hotkey: str,
        callback: Callable[..., object],
        description: str = ""
    ):
        """
        Register a hotkey.
        
        Args:
            hotkey: Hotkey string (e.g., "ctrl+shift+t")
            callback: Function to call when hotkey is pressed
            description: Optional description
        """
        if not KEYBOARD_AVAILABLE:
            return
        
        self.hotkeys[hotkey] = {
            'callback': callback,
            'description': description
        }
        
        if self.running:
            try:
                keyboard.add_hotkey(hotkey, callback)
            except Exception as e:
                print(f"Warning: Failed to register hotkey {hotkey}: {e}")
    
    def register_defaults(
        self,
        on_toggle: Callable[..., object] | None = None,
        on_pause: Callable[..., object] | None = None,
        on_cycle_language: Callable[..., object] | None = None,
        on_transparency_up: Callable[..., object] | None = None,
        on_transparency_down: Callable[..., object] | None = None
    ):
        """Register default hotkeys."""
        if on_toggle:
            self.register(
                self.default_hotkeys['toggle'],
                on_toggle,
                "Toggle translation on/off"
            )
        
        if on_pause:
            self.register(
                self.default_hotkeys['pause'],
                on_pause,
                "Pause/Resume translation"
            )
        
        if on_cycle_language:
            self.register(
                self.default_hotkeys['cycle_language'],
                on_cycle_language,
                "Cycle target language"
            )
        
        if on_transparency_up:
            self.register(
                self.default_hotkeys['transparency_up'],
                on_transparency_up,
                "Increase overlay transparency"
            )
        
        if on_transparency_down:
            self.register(
                self.default_hotkeys['transparency_down'],
                on_transparency_down,
                "Decrease overlay transparency"
            )
    
    def unregister(self, hotkey: str):
        """Unregister a hotkey."""
        if not KEYBOARD_AVAILABLE:
            return
        
        if hotkey in self.hotkeys:
            try:
                keyboard.remove_hotkey(hotkey)
            except:
                pass
            del self.hotkeys[hotkey]
    
    def start(self):
        """Start hotkey monitoring."""
        if not KEYBOARD_AVAILABLE:
            return
        
        if not self.running:
            self.running = True
            # Register all hotkeys
            for hotkey, info in self.hotkeys.items():
                try:
                    keyboard.add_hotkey(hotkey, info['callback'])
                except Exception as e:
                    print(f"Warning: Failed to register hotkey {hotkey}: {e}")
    
    def stop(self):
        """Stop hotkey monitoring."""
        if not KEYBOARD_AVAILABLE:
            return
        
        self.running = False
        # Unregister all hotkeys
        for hotkey in list(self.hotkeys.keys()):
            try:
                keyboard.remove_hotkey(hotkey)
            except:
                pass
        self.hotkeys.clear()
    
    def get_registered_hotkeys(self) -> dict:
        """Get list of registered hotkeys."""
        return {
            hotkey: info['description']
            for hotkey, info in self.hotkeys.items()
        }

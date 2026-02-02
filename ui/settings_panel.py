"""
Settings panel GUI.
"""

from __future__ import annotations

import tkinter as tk
from typing import Callable
from tkinter import ttk
from utils.config import AppConfig


class SettingsPanel:
    """
    Settings panel for application configuration.
    
    Example:
        >>> panel = SettingsPanel(config)
        >>> panel.set_on_save(save_callback)
        >>> panel.show()
    """
    
    def __init__(self, config: AppConfig):
        """
        Initialize settings panel.
        
        Args:
            config: Current application configuration
        """
        self.config = config
        self.root = None
        self.on_save: Callable[..., object] | None = None
        
        # Language options
        self.languages = {
            "Auto-detect": "auto",
            "English": "en",
            "Spanish": "es",
            "French": "fr",
            "German": "de",
            "Italian": "it",
            "Portuguese": "pt",
            "Russian": "ru",
            "Japanese": "ja",
            "Chinese": "zh",
            "Korean": "ko",
            "Arabic": "ar",
            "Hindi": "hi",
            "Bengali": "bn",
            "Tamil": "ta",
            "Telugu": "te",
        }
    
    def _create_widgets(self):
        """Create GUI widgets."""
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        row = 0
        
        # Source Language
        ttk.Label(main_frame, text="Source Language:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.source_lang_var = tk.StringVar(value=self.config.source_language)
        source_combo = ttk.Combobox(main_frame, textvariable=self.source_lang_var, values=list(self.languages.keys()))
        source_combo.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        row += 1
        
        # Target Language
        ttk.Label(main_frame, text="Target Language:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.target_lang_var = tk.StringVar()
        # Set current target language
        for name, code in self.languages.items():
            if code == self.config.target_language:
                self.target_lang_var.set(name)
                break
        if not self.target_lang_var.get():
            self.target_lang_var.set("Spanish")
        
        target_combo = ttk.Combobox(main_frame, textvariable=self.target_lang_var, values=list(self.languages.keys()))
        target_combo.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        row += 1
        
        # Capture Mode
        ttk.Label(main_frame, text="Capture:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.capture_mode_var = tk.StringVar(value=getattr(self.config, "capture_mode", "focused_window"))
        capture_frame = ttk.Frame(main_frame)
        capture_frame.grid(row=row, column=1, sticky=tk.W, pady=5)
        ttk.Radiobutton(capture_frame, text="Focused window", variable=self.capture_mode_var, value="focused_window").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(capture_frame, text="Full screen", variable=self.capture_mode_var, value="full_screen").pack(side=tk.LEFT, padx=5)
        row += 1
        
        # Capture Interval
        ttk.Label(main_frame, text="Capture Interval (seconds):").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.interval_var = tk.DoubleVar(value=self.config.capture_interval)
        interval_scale = ttk.Scale(main_frame, from_=0.1, to=2.0, variable=self.interval_var, orient=tk.HORIZONTAL)
        interval_scale.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        self.interval_label = ttk.Label(main_frame, text=f"{self.config.capture_interval:.1f}s")
        self.interval_label.grid(row=row, column=2, padx=5)
        interval_scale.configure(command=lambda v: self.interval_label.config(text=f"{float(v):.1f}s"))
        row += 1
        
        # Confidence Threshold
        ttk.Label(main_frame, text="Confidence Threshold:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.confidence_var = tk.DoubleVar(value=self.config.confidence_threshold)
        confidence_scale = ttk.Scale(main_frame, from_=0.3, to=1.0, variable=self.confidence_var, orient=tk.HORIZONTAL)
        confidence_scale.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        self.confidence_label = ttk.Label(main_frame, text=f"{self.config.confidence_threshold:.2f}")
        self.confidence_label.grid(row=row, column=2, padx=5)
        confidence_scale.configure(command=lambda v: self.confidence_label.config(text=f"{float(v):.2f}"))
        row += 1
        
        # Quality Mode
        ttk.Label(main_frame, text="Quality Mode:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.quality_var = tk.StringVar(value=self.config.quality_mode)
        quality_frame = ttk.Frame(main_frame)
        quality_frame.grid(row=row, column=1, sticky=tk.W, pady=5)
        ttk.Radiobutton(quality_frame, text="Speed", variable=self.quality_var, value="speed").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(quality_frame, text="Balanced", variable=self.quality_var, value="balanced").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(quality_frame, text="Quality", variable=self.quality_var, value="quality").pack(side=tk.LEFT, padx=5)
        row += 1
        
        # Overlay Transparency
        ttk.Label(main_frame, text="Overlay Transparency:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.transparency_var = tk.DoubleVar(value=self.config.overlay_transparency)
        transparency_scale = ttk.Scale(main_frame, from_=0.0, to=1.0, variable=self.transparency_var, orient=tk.HORIZONTAL)
        transparency_scale.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        self.transparency_label = ttk.Label(main_frame, text=f"{int(self.config.overlay_transparency * 100)}%")
        self.transparency_label.grid(row=row, column=2, padx=5)
        transparency_scale.configure(command=lambda v: self.transparency_label.config(text=f"{int(float(v) * 100)}%"))
        row += 1
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=row, column=0, columnspan=3, pady=20)
        
        ttk.Button(button_frame, text="Save", command=self._on_save).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Cancel", command=self._on_cancel).pack(side=tk.LEFT, padx=5)
        
        # Configure grid weights
        main_frame.columnconfigure(1, weight=1)
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
    
    def _on_save(self):
        """Handle save button click."""
        # Update config from widgets
        source_lang_name = self.source_lang_var.get()
        self.config.source_language = self.languages.get(source_lang_name, "auto")
        
        target_lang_name = self.target_lang_var.get()
        self.config.target_language = self.languages.get(target_lang_name, "es")
        
        self.config.capture_mode = self.capture_mode_var.get()
        self.config.capture_interval = self.interval_var.get()
        self.config.confidence_threshold = self.confidence_var.get()
        self.config.quality_mode = self.quality_var.get()
        self.config.overlay_transparency = self.transparency_var.get()
        
        # Call save callback
        if self.on_save:
            self.on_save(self.config)
        
        self.root.destroy()
    
    def _on_cancel(self):
        """Handle cancel button click."""
        self.root.destroy()
    
    def set_on_save(self, callback: Callable[..., object]):
        """Set save callback."""
        self.on_save = callback
    
    def show(self):
        """Show settings panel."""
        self.root = tk.Tk()
        self.root.title("Screen Translator - Settings")
        self.root.geometry("500x350")
        self.root.resizable(False, False)
        
        self._create_widgets()
        self.root.mainloop()
    
    def close(self):
        """Close settings panel."""
        if self.root:
            self.root.destroy()

"""
Configuration management with persistence.
"""

import json
import os
from dataclasses import dataclass, asdict


@dataclass
class AppConfig:
    """Application configuration."""
    target_language: str = "es"
    source_language: str = "auto"  # "auto" for auto-detect
    capture_interval: float = 0.5
    capture_mode: str = "focused_window"  # "full_screen" or "focused_window"
    confidence_threshold: float = 0.6
    overlay_transparency: float = 0.8  # 0.0 to 1.0
    quality_mode: str = "balanced"  # "speed", "balanced", "quality"
    cache_file: str = "translation_cache.json"
    excluded_regions: list[tuple[int, int, int, int]] | None = None  # List of (x1, y1, x2, y2) tuples
    
    def __post_init__(self):
        """Initialize default values."""
        if self.excluded_regions is None:
            self.excluded_regions = []


class ConfigManager:
    """
    Manages application configuration with file persistence.
    
    Example:
        >>> config_mgr = ConfigManager("config.json")
        >>> config = config_mgr.load()
        >>> config.target_language = "fr"
        >>> config_mgr.save(config)
    """
    
    def __init__(self, config_file: str = "app_config.json"):
        """
        Initialize config manager.
        
        Args:
            config_file: Path to configuration file
        """
        self.config_file = config_file
    
    def load(self) -> AppConfig:
        """
        Load configuration from file.
        
        Returns:
            AppConfig object
        """
        if not os.path.exists(self.config_file):
            return AppConfig()
        
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            # Defaults for keys added in later versions
            data.setdefault("capture_mode", "focused_window")
            # Create config from dict
            config = AppConfig(**data)
            return config
        except Exception as e:
            print(f"Warning: Failed to load config: {e}")
            return AppConfig()
    
    def save(self, config: AppConfig):
        """
        Save configuration to file.
        
        Args:
            config: AppConfig object to save
        """
        try:
            # Convert to dict
            data = asdict(config)
            
            # Save to temporary file first (atomic write)
            temp_file = self.config_file + '.tmp'
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            # Atomic rename
            if os.path.exists(self.config_file):
                os.remove(self.config_file)
            os.rename(temp_file, self.config_file)
            
        except Exception as e:
            print(f"Warning: Failed to save config: {e}")
    
    def get_default(self) -> AppConfig:
        """Get default configuration."""
        return AppConfig()

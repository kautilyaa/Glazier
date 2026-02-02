"""
Translation cache with LRU eviction policy and disk persistence.

Implements a fast, memory-efficient cache for translations to avoid
repeated API calls for the same text.
"""

import hashlib
import json
import os
from dataclasses import dataclass, field, asdict
from datetime import datetime
from collections import OrderedDict


@dataclass
class CacheEntry:
    """Cache entry for a translation."""
    key: str  # hash(text + source_lang + target_lang)
    translation: str
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    usage_count: int = 0
    confidence: float = 1.0
    
    @classmethod
    def from_dict(cls, data: dict):
        """Create CacheEntry from dictionary."""
        return cls(
            key=data['key'],
            translation=data['translation'],
            timestamp=data.get('timestamp', datetime.now().isoformat()),
            usage_count=data.get('usage_count', 0),
            confidence=data.get('confidence', 1.0)
        )


class TranslationCache:
    """
    LRU cache for translations with configurable size limit and disk persistence.
    
    Example:
        >>> cache = TranslationCache(max_size=10000, cache_file="cache.json")
        >>> cache.put("Hello", "en", "es", "Hola")
        >>> cache.save_to_disk()  # Persist to disk
        >>> cache.load_from_disk()  # Load from disk
    """
    
    def __init__(self, max_size: int = 10000, cache_file: str | None = None):
        """
        Initialize translation cache.
        
        Args:
            max_size: Maximum number of entries before eviction (default: 10000)
            cache_file: Path to cache file for persistence (default: None)
        """
        self.max_size = max_size
        self.cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self.hits = 0
        self.misses = 0
        self.cache_file = cache_file
        self._save_counter = 0
        self._save_interval = 100  # Save every 100 operations
    
    def _generate_key(self, text: str, source_lang: str, target_lang: str) -> str:
        """
        Generate cache key from text and language pair.
        
        Args:
            text: Source text to translate
            source_lang: Source language code
            target_lang: Target language code
            
        Returns:
            MD5 hash of the combined string
        """
        combined = f"{text}|{source_lang}|{target_lang}"
        return hashlib.md5(combined.encode('utf-8')).hexdigest()
    
    def get(self, text: str, source_lang: str, target_lang: str) -> str | None:
        """
        Get translation from cache.
        
        Args:
            text: Source text
            source_lang: Source language code
            target_lang: Target language code
            
        Returns:
            Translated text if found, None otherwise
        """
        key = self._generate_key(text, source_lang, target_lang)
        
        if key in self.cache:
            # Move to end (most recently used)
            entry = self.cache.pop(key)
            entry.usage_count += 1
            self.cache[key] = entry
            self.hits += 1
            
            # Periodic save
            self._save_counter += 1
            if self._save_counter >= self._save_interval:
                self.save_to_disk()
                self._save_counter = 0
            
            return entry.translation
        
        self.misses += 1
        return None
    
    def put(self, text: str, source_lang: str, target_lang: str, translation: str):
        """
        Store translation in cache.
        
        Args:
            text: Source text
            source_lang: Source language code
            target_lang: Target language code
            translation: Translated text
        """
        key = self._generate_key(text, source_lang, target_lang)
        
        # Remove if already exists
        if key in self.cache:
            self.cache.pop(key)
        
        # Add new entry
        entry = CacheEntry(
            key=key,
            translation=translation,
            timestamp=datetime.now().isoformat(),
            usage_count=1
        )
        self.cache[key] = entry
        
        # Evict oldest if over limit
        if len(self.cache) > self.max_size:
            # Remove least recently used (first item)
            self.cache.popitem(last=False)
        
        # Periodic save
        self._save_counter += 1
        if self._save_counter >= self._save_interval:
            self.save_to_disk()
            self._save_counter = 0
    
    def get_hit_rate(self) -> float:
        """
        Calculate cache hit rate.
        
        Returns:
            Hit rate as float between 0.0 and 1.0
        """
        total = self.hits + self.misses
        if total == 0:
            return 0.0
        return self.hits / total
    
    def clear(self):
        """Clear all cache entries."""
        self.cache.clear()
        self.hits = 0
        self.misses = 0
        if self.cache_file and os.path.exists(self.cache_file):
            try:
                os.remove(self.cache_file)
            except:
                pass
    
    def get_stats(self) -> dict:
        """
        Get cache statistics.
        
        Returns:
            Dictionary with cache statistics
        """
        return {
            'size': len(self.cache),
            'max_size': self.max_size,
            'hits': self.hits,
            'misses': self.misses,
            'hit_rate': self.get_hit_rate()
        }
    
    def cleanup_old_entries(self, max_age_hours: int = 24):
        """
        Remove entries older than specified hours.
        
        Args:
            max_age_hours: Maximum age in hours before eviction
        """
        current_time = datetime.now()
        keys_to_remove = []
        
        for key, entry in self.cache.items():
            try:
                entry_time = datetime.fromisoformat(entry.timestamp)
                age_hours = (current_time - entry_time).total_seconds() / 3600
                if age_hours > max_age_hours:
                    keys_to_remove.append(key)
            except:
                # Invalid timestamp, remove entry
                keys_to_remove.append(key)
        
        for key in keys_to_remove:
            self.cache.pop(key, None)
    
    def save_to_disk(self):
        """Save cache to disk."""
        if not self.cache_file:
            return
        
        try:
            # Prepare data for serialization
            cache_data = {
                'entries': [asdict(entry) for entry in self.cache.values()],
                'hits': self.hits,
                'misses': self.misses,
                'max_size': self.max_size
            }
            
            # Save to temporary file first, then rename (atomic operation)
            temp_file = self.cache_file + '.tmp'
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, indent=2, ensure_ascii=False)
            
            # Atomic rename
            if os.path.exists(self.cache_file):
                os.remove(self.cache_file)
            os.rename(temp_file, self.cache_file)
            
        except Exception as e:
            print(f"Warning: Failed to save cache to disk: {e}")
    
    def load_from_disk(self):
        """Load cache from disk."""
        if not self.cache_file or not os.path.exists(self.cache_file):
            return
        
        try:
            with open(self.cache_file, 'r', encoding='utf-8') as f:
                cache_data = json.load(f)
            
            # Restore entries
            self.cache.clear()
            for entry_data in cache_data.get('entries', []):
                entry = CacheEntry.from_dict(entry_data)
                self.cache[entry.key] = entry
            
            # Restore statistics
            self.hits = cache_data.get('hits', 0)
            self.misses = cache_data.get('misses', 0)
            self.max_size = cache_data.get('max_size', self.max_size)
            
            # Sort by usage_count (most used first) to maintain LRU order
            sorted_items = sorted(
                self.cache.items(),
                key=lambda x: x[1].usage_count,
                reverse=True
            )
            self.cache = OrderedDict(sorted_items[:self.max_size])
            
            print(f"Loaded {len(self.cache)} cache entries from disk")
            
        except Exception as e:
            print(f"Warning: Failed to load cache from disk: {e}")

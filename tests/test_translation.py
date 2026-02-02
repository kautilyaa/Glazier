"""
Unit tests for translation and caching.
"""

import unittest
import os
import tempfile
from translation.translator import Translator
from translation.cache import TranslationCache, CacheEntry


class TestTranslationCache(unittest.TestCase):
    """Test cases for TranslationCache."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.cache = TranslationCache(max_size=100)
    
    def test_cache_put_get(self):
        """Test basic cache put and get operations."""
        self.cache.put("Hello", "en", "es", "Hola")
        result = self.cache.get("Hello", "en", "es")
        self.assertEqual(result, "Hola")
    
    def test_cache_miss(self):
        """Test cache miss returns None."""
        result = self.cache.get("Nonexistent", "en", "es")
        self.assertIsNone(result)
    
    def test_cache_lru_eviction(self):
        """Test LRU eviction when cache is full."""
        # Fill cache beyond max_size
        for i in range(150):
            self.cache.put(f"Text{i}", "en", "es", f"Translation{i}")
        
        # Cache should be at max_size
        self.assertLessEqual(len(self.cache.cache), 100)
        
        # Oldest entries should be evicted
        result = self.cache.get("Text0", "en", "es")
        self.assertIsNone(result)  # Should be evicted
    
    def test_cache_hit_rate(self):
        """Test cache hit rate calculation."""
        self.cache.put("Hello", "en", "es", "Hola")
        self.cache.get("Hello", "en", "es")  # Hit
        self.cache.get("World", "en", "es")  # Miss
        
        hit_rate = self.cache.get_hit_rate()
        self.assertEqual(hit_rate, 0.5)  # 1 hit, 1 miss
    
    def test_cache_persistence(self):
        """Test cache save and load from disk."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            cache_file = f.name
        
        try:
            cache = TranslationCache(max_size=10, cache_file=cache_file)
            cache.put("Hello", "en", "es", "Hola")
            cache.save_to_disk()
            
            # Create new cache and load
            new_cache = TranslationCache(max_size=10, cache_file=cache_file)
            new_cache.load_from_disk()
            
            result = new_cache.get("Hello", "en", "es")
            self.assertEqual(result, "Hola")
        finally:
            if os.path.exists(cache_file):
                os.remove(cache_file)
    
    def test_cache_cleanup(self):
        """Test cache cleanup removes old entries."""
        cache = TranslationCache(max_size=100)
        cache.put("Hello", "en", "es", "Hola")
        
        # Manually set old timestamp
        for entry in cache.cache.values():
            entry.timestamp = "2020-01-01T00:00:00"
        
        cache.cleanup_old_entries(max_age_hours=1)
        self.assertEqual(len(cache.cache), 0)


class TestTranslator(unittest.TestCase):
    """Test cases for Translator."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.translator = Translator(target_lang="es", cache_size=100)
    
    def test_translation_caching(self):
        """Test that translations are cached."""
        # First call - should hit API (or return original if offline)
        result1 = self.translator.translate("Hello", source_lang="en")
        
        # Second call - should hit cache
        result2 = self.translator.translate("Hello", source_lang="en")
        
        # Results should be the same
        self.assertEqual(result1, result2)
        
        # Cache should have entry
        stats = self.translator.get_cache_stats()
        self.assertGreater(stats['size'], 0)
    
    def test_empty_text(self):
        """Test translation of empty text."""
        result = self.translator.translate("", source_lang="en")
        self.assertEqual(result, "")
        
        result = self.translator.translate("   ", source_lang="en")
        self.assertEqual(result, "   ")
    
    def test_target_language_change(self):
        """Test changing target language clears cache."""
        self.translator.translate("Hello", source_lang="en")
        stats_before = self.translator.get_cache_stats()
        self.assertGreater(stats_before['size'], 0)
        
        self.translator.set_target_language("fr")
        stats_after = self.translator.get_cache_stats()
        self.assertEqual(stats_after['size'], 0)


if __name__ == '__main__':
    unittest.main()

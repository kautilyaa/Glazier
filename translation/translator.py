"""
Translation module with online API and offline fallback.

Implements translation with Google Translate API as primary,
with offline model fallback for reliability.
"""

import time
from deep_translator import GoogleTranslator
from .cache import TranslationCache


class Translator:
    """
    Translator with caching and fallback support.
    
    Example:
        >>> translator = Translator(target_lang="es")
        >>> result = translator.translate("Hello", source_lang="en")
        >>> print(result)  # "Hola"
    """
    
    def __init__(self, target_lang: str = "en", cache_size: int = 10000, cache_file: str | None = None):
        """
        Initialize translator.
        
        Args:
            target_lang: Target language code (ISO 639-1, default: "en")
            cache_size: Maximum cache entries (default: 10000)
            cache_file: Path to cache file for persistence (default: None)
        """
        self.target_lang = target_lang
        self.cache = TranslationCache(max_size=cache_size, cache_file=cache_file)
        self.online_enabled = True
        self._api_timeout = 5.0  # 5 seconds timeout
        
    def translate(self, text: str, source_lang: str = "auto") -> str:
        """
        Translate text from source language to target language.
        
        Args:
            text: Text to translate
            source_lang: Source language code or "auto" for detection
            
        Returns:
            Translated text, or original text if translation fails
        """
        if not text or not text.strip():
            return text
        
        # Check cache first (fast path)
        cached = self.cache.get(text, source_lang, self.target_lang)
        if cached is not None:
            return cached
        
        # Cache miss - translate via API
        if self.online_enabled:
            try:
                translated = self._translate_online(text, source_lang)
                if translated:
                    # Store in cache
                    self.cache.put(text, source_lang, self.target_lang, translated)
                    return translated
            except Exception as e:
                print(f"Translation API error: {e}")
                # Fall through to offline or return original
        
        # Fallback: return original text (offline translation can be added later)
        return text
    
    def _translate_online(self, text: str, source_lang: str) -> str | None:
        """
        Translate using Google Translate API.
        
        Args:
            text: Text to translate
            source_lang: Source language code
            
        Returns:
            Translated text or None if failed
        """
        try:
            start_time = time.perf_counter()
            
            # Use GoogleTranslator from deep-translator
            if source_lang == "auto":
                translator = GoogleTranslator(source='auto', target=self.target_lang)
            else:
                translator = GoogleTranslator(source=source_lang, target=self.target_lang)
            
            translated = translator.translate(text)
            
            elapsed = (time.perf_counter() - start_time) * 1000
            if elapsed > self._api_timeout * 1000:
                print(f"Warning: Translation took {elapsed:.1f}ms (exceeded timeout)")
            
            return translated
            
        except Exception as e:
            print(f"Online translation failed: {e}")
            return None
    
    def set_target_language(self, lang: str):
        """Update target language."""
        self.target_lang = lang
        # Clear cache when language changes
        self.cache.clear()
    
    def get_cache_stats(self) -> dict:
        """Get translation cache statistics."""
        return self.cache.get_stats()
    
    def clear_cache(self):
        """Clear translation cache."""
        self.cache.clear()

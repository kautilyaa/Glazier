"""Translation module with caching and API integration."""

from .translator import Translator
from .cache import TranslationCache, CacheEntry

__all__ = ['Translator', 'TranslationCache', 'CacheEntry']

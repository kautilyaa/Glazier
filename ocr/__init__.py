"""OCR text detection module."""

from .text_detector import TextDetector
from .text_region import TextRegion, FontInfo, InpaintingMethod

__all__ = ['TextDetector', 'TextRegion', 'FontInfo', 'InpaintingMethod']

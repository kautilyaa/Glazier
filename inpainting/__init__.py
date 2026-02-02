"""Inpainting module for removing text from images."""

from .inpainter import Inpainter
from .ai_inpainter import AdaptiveInpainter, LaMaInpainter

__all__ = ['Inpainter', 'AdaptiveInpainter', 'LaMaInpainter']

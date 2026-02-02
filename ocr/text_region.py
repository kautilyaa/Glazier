"""
Text region data structures for OCR results.
"""

from dataclasses import dataclass
from enum import Enum


class InpaintingMethod(Enum):
    """Inpainting method selection based on background complexity."""
    FAST = "fast"      # OpenCV TELEA (simple backgrounds)
    MEDIUM = "medium"  # OpenCV NS (medium complexity)
    QUALITY = "quality"  # LaMa AI (complex backgrounds)


@dataclass
class FontInfo:
    """Font information extracted from OCR."""
    family: str = "Arial"  # Font family name
    size: int = 12  # Font size in pixels
    is_serif: bool = False
    is_monospace: bool = False
    is_bold: bool = False
    is_italic: bool = False


@dataclass
class TextRegion:
    """
    Represents a detected text region on the screen.
    
    Example:
        >>> region = TextRegion(
        ...     id="text_1",
        ...     bbox=(100, 200, 300, 250),
        ...     original_text="Hello World",
        ...     confidence=0.95
        ... )
    """
    id: str  # Unique identifier
    bbox: tuple[int, int, int, int]  # (x1, y1, x2, y2) bounding box
    polygon: list[tuple[int, int]]  # Precise boundary points
    original_text: str
    detected_language: str = "en"  # ISO 639-1 code
    confidence: float = 1.0  # 0.0 to 1.0
    background_complexity: float = 0.0  # 0 to 100 (calculated later)
    inpainting_method: InpaintingMethod | None = None  # Determined during analysis
    font_info: FontInfo | None = None  # Extracted font information
    
    def __post_init__(self):
        """Validate and set defaults after initialization."""
        if self.confidence < 0.0 or self.confidence > 1.0:
            raise ValueError(f"Confidence must be between 0.0 and 1.0, got {self.confidence}")
        
        if len(self.bbox) != 4:
            raise ValueError(f"Bbox must have 4 elements (x1, y1, x2, y2), got {len(self.bbox)}")
        
        # Ensure polygon is not empty
        if not self.polygon:
            # Create polygon from bbox if not provided
            x1, y1, x2, y2 = self.bbox
            self.polygon = [
                (x1, y1), (x2, y1), (x2, y2), (x1, y2)
            ]

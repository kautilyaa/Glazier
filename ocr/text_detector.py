"""
OCR text detection using PaddleOCR with EasyOCR fallback.

This module provides text detection and recognition with GPU acceleration support.
The OCR model is initialized once at startup for performance.
Falls back to EasyOCR if PaddleOCR fails to initialize.

On macOS, PaddleOCR is skipped by default to avoid __CFDataValidateRange assertion
(Core Foundation). Use EasyOCR on darwin unless GLAZIER_MACOS_USE_PADDLE=1 is set.
"""

import os
import sys
import numpy as np
import time
from typing import TYPE_CHECKING

# On macOS, Paddle/PaddleOCR can trigger CFData assertion crash. Use EasyOCR only by default.
_USE_PADDLE_ON_MACOS = os.environ.get("GLAZIER_MACOS_USE_PADDLE") == "1"
SKIP_PADDLE_ON_MACOS = sys.platform == "darwin" and not _USE_PADDLE_ON_MACOS

if TYPE_CHECKING:
    from typing import Optional

# Only import PaddleOCR when not on macOS (or when explicitly enabled). Importing paddleocr
# loads Paddle/PaddleX and can trigger __CFDataValidateRange assertion on darwin.
if not SKIP_PADDLE_ON_MACOS:
    try:
        from paddleocr import PaddleOCR
        PADDLEOCR_AVAILABLE = True
    except ImportError:
        PADDLEOCR_AVAILABLE = False
        PaddleOCR = None  # type: ignore[misc, assignment]
else:
    PADDLEOCR_AVAILABLE = False
    PaddleOCR = None  # type: ignore[misc, assignment]

try:
    import easyocr
    EASYOCR_AVAILABLE = True
except ImportError:
    EASYOCR_AVAILABLE = False

from .text_region import TextRegion


class TextDetector:
    """
    Text detector using PaddleOCR with EasyOCR fallback.
    
    The OCR model is loaded once at initialization to avoid per-frame loading overhead.
    Attempts to use PaddleOCR first, falls back to EasyOCR if PaddleOCR fails.
    
    Example:
        >>> detector = TextDetector(use_gpu=True)
        >>> regions = detector.detect_text(frame)
        >>> print(f"Detected {len(regions)} text regions")
    """
    
    def __init__(self, use_gpu: bool = True, lang: str = 'en', confidence_threshold: float = 0.6):
        """
        Initialize OCR text detector (PaddleOCR preferred, EasyOCR fallback).
        
        Args:
            use_gpu: Whether to use GPU acceleration (default: True)
            lang: Language code for OCR (default: 'en')
            confidence_threshold: Minimum confidence to accept detection (default: 0.6)
        """
        self.use_gpu = use_gpu
        self.lang = lang
        self.confidence_threshold = confidence_threshold
        self.ocr = None
        self.ocr_type = None  # 'paddleocr' or 'easyocr'
        self._initialized = False
        
        print(f"Initializing OCR (GPU: {use_gpu}, Language: {lang})...")
        self._initialize_ocr()
    
    def _initialize_ocr(self):
        """Initialize OCR model (PaddleOCR preferred, EasyOCR fallback)."""
        # On macOS, skip PaddleOCR to avoid __CFDataValidateRange assertion (Core Foundation).
        if SKIP_PADDLE_ON_MACOS:
            if PADDLEOCR_AVAILABLE:
                print("Info: Skipping PaddleOCR on macOS to avoid CFData crash. Using EasyOCR.")
                print("      To try PaddleOCR anyway: GLAZIER_MACOS_USE_PADDLE=1")
            if EASYOCR_AVAILABLE and self._init_easyocr():
                return
            raise RuntimeError(
                "EasyOCR is required on macOS (PaddleOCR disabled). Install with: pip install easyocr"
            )
        # Try PaddleOCR first
        if PADDLEOCR_AVAILABLE:
            try:
                # Try GPU first
                self.ocr = PaddleOCR(
                    use_angle_cls=True,
                    lang=self.lang,
                    use_gpu=self.use_gpu,
                    show_log=False
                )
                self.ocr_type = 'paddleocr'
                self._initialized = True
                print("PaddleOCR initialized successfully (GPU mode)")
                return
            except Exception as e:
                print(f"Warning: Failed to initialize PaddleOCR with GPU: {e}")
                print("Trying PaddleOCR with CPU mode...")
                try:
                    self.ocr = PaddleOCR(
                        use_angle_cls=True,
                        lang=self.lang,
                        use_gpu=False,
                        show_log=False
                    )
                    self.ocr_type = 'paddleocr'
                    self.use_gpu = False
                    self._initialized = True
                    print("PaddleOCR initialized successfully (CPU mode)")
                    return
                except Exception as e2:
                    print(f"Warning: Failed to initialize PaddleOCR: {e2}")
                    print("Falling back to EasyOCR...")
        
        # Fallback to EasyOCR
        if EASYOCR_AVAILABLE and self._init_easyocr():
            return
        
        # If both fail
        error_msg = "Failed to initialize any OCR engine. "
        if not PADDLEOCR_AVAILABLE and not EASYOCR_AVAILABLE:
            error_msg += "Neither PaddleOCR nor EasyOCR is installed."
        else:
            error_msg += "Please check your installation."
        print(f"Error: {error_msg}")
        self._initialized = False
        raise RuntimeError(error_msg)
    
    def _init_easyocr(self) -> bool:
        """Initialize EasyOCR (GPU then CPU fallback). Returns True if initialized."""
        try:
            lang_list = self._get_easyocr_languages()
            self.ocr = easyocr.Reader(lang_list, gpu=self.use_gpu)
            self.ocr_type = 'easyocr'
            self._initialized = True
            print(f"EasyOCR initialized successfully (GPU: {self.use_gpu})")
            return True
        except Exception as e:
            print(f"Warning: Failed to initialize EasyOCR with GPU: {e}")
            print("Trying EasyOCR with CPU mode...")
            try:
                lang_list = self._get_easyocr_languages()
                self.ocr = easyocr.Reader(lang_list, gpu=False)
                self.ocr_type = 'easyocr'
                self.use_gpu = False
                self._initialized = True
                print("EasyOCR initialized successfully (CPU mode)")
                return True
            except Exception as e2:
                print(f"Error: Failed to initialize EasyOCR: {e2}")
                return False
    
    def _map_language_to_easyocr(self, lang: str) -> str:
        """
        Map language code to EasyOCR language code.
        
        Args:
            lang: Language code (e.g., 'en', 'es', 'fr')
            
        Returns:
            EasyOCR language code
        """
        # EasyOCR language mapping (ISO 639-1 -> EasyOCR code)
        lang_map = {
            'en': 'en',
            'es': 'es',
            'fr': 'fr',
            'de': 'de',
            'it': 'it',
            'pt': 'pt',
            'ru': 'ru',
            'ja': 'ja',
            'zh': 'ch_sim',  # Simplified Chinese
            'ko': 'ko',
            'ar': 'ar',
            'hi': 'hi',     # Hindi (Devanagari)
            'bn': 'bn',     # Bengali
            'ta': 'ta',     # Tamil
            'te': 'te',     # Telugu
        }
        return lang_map.get(lang.lower(), 'en')  # Default to English
    
    def _get_easyocr_languages(self) -> list[str]:
        """Return list of EasyOCR language codes (e.g. ['en', 'hi'] for mixed)."""
        primary = self._map_language_to_easyocr(self.lang)
        # For Indic languages, include English so mixed English+local script is detected
        if self.lang.lower() in ('hi', 'bn', 'ta', 'te'):
            return ['en', primary] if primary != 'en' else ['en']
        return [primary]
    
    def detect_text(self, frame: np.ndarray) -> list[TextRegion]:
        """
        Detect and extract text from a frame.
        
        Args:
            frame: NumPy array of shape (height, width, channels) representing the image
            
        Returns:
            List of TextRegion objects representing detected text
        """
        if not self._initialized or self.ocr is None:
            return []
        
        try:
            # Convert RGBA to RGB if needed (both engines expect RGB)
            if len(frame.shape) == 3 and frame.shape[2] == 4:
                frame_rgb = frame[:, :, :3]
            elif len(frame.shape) == 3:
                frame_rgb = frame
            else:
                # Grayscale to RGB
                import cv2
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_GRAY2RGB)
            
            # Run OCR based on engine type
            if self.ocr_type == 'paddleocr':
                return self._detect_with_paddleocr(frame_rgb)
            elif self.ocr_type == 'easyocr':
                return self._detect_with_easyocr(frame_rgb)
            else:
                return []
            
        except Exception as e:
            print(f"Error in text detection: {e}")
            return []
    
    def _detect_with_paddleocr(self, frame_rgb: np.ndarray) -> list[TextRegion]:
        """Detect text using PaddleOCR."""
        text_regions = []
        
        # Run PaddleOCR
        results = self.ocr.ocr(frame_rgb, cls=True)
        
        if results is None or len(results) == 0:
            return []
        
        # PaddleOCR returns results as list of lists
        # Each detection: [[[x1,y1], [x2,y2], [x3,y3], [x4,y4]], (text, confidence)]
        for line in results[0] if results[0] else []:
            if line is None or len(line) < 2:
                continue
            
            # Extract polygon and text info
            polygon_coords = line[0]  # [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
            text_info = line[1]  # (text, confidence)
            
            if text_info is None or len(text_info) < 2:
                continue
            
            text, confidence = text_info
            
            # Filter by confidence threshold
            if confidence < self.confidence_threshold:
                continue
            
            # Convert polygon to list of tuples
            polygon = [(int(coord[0]), int(coord[1])) for coord in polygon_coords]
            
            # Calculate bounding box from polygon
            x_coords = [p[0] for p in polygon]
            y_coords = [p[1] for p in polygon]
            x1, x2 = min(x_coords), max(x_coords)
            y1, y2 = min(y_coords), max(y_coords)
            bbox = (x1, y1, x2, y2)
            
            # Generate unique ID
            region_id = f"text_{len(text_regions)}_{int(time.time() * 1000)}"
            
            # Create TextRegion
            region = TextRegion(
                id=region_id,
                bbox=bbox,
                polygon=polygon,
                original_text=text,
                detected_language=self.lang,  # PaddleOCR doesn't detect language, use default
                confidence=confidence
            )
            
            text_regions.append(region)
        
        return text_regions
    
    def _detect_with_easyocr(self, frame_rgb: np.ndarray) -> list[TextRegion]:
        """Detect text using EasyOCR."""
        text_regions = []
        
        # Run EasyOCR
        results = self.ocr.readtext(frame_rgb)
        
        if results is None or len(results) == 0:
            return []
        
        # EasyOCR returns: [([[x1,y1], [x2,y2], [x3,y3], [x4,y4]], text, confidence), ...]
        for detection in results:
            if detection is None or len(detection) < 3:
                continue
            
            polygon_coords = detection[0]  # [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
            text = detection[1]  # text string
            confidence = detection[2]  # confidence score
            
            # Filter by confidence threshold
            if confidence < self.confidence_threshold:
                continue
            
            # Convert polygon to list of tuples
            polygon = [(int(coord[0]), int(coord[1])) for coord in polygon_coords]
            
            # Calculate bounding box from polygon
            x_coords = [p[0] for p in polygon]
            y_coords = [p[1] for p in polygon]
            x1, x2 = min(x_coords), max(x_coords)
            y1, y2 = min(y_coords), max(y_coords)
            bbox = (x1, y1, x2, y2)
            
            # Generate unique ID
            region_id = f"text_{len(text_regions)}_{int(time.time() * 1000)}"
            
            # Create TextRegion
            region = TextRegion(
                id=region_id,
                bbox=bbox,
                polygon=polygon,
                original_text=text,
                detected_language=self.lang,  # EasyOCR doesn't detect language, use default
                confidence=float(confidence)
            )
            
            text_regions.append(region)
        
        return text_regions
    
    def is_initialized(self) -> bool:
        """Check if OCR is initialized and ready."""
        return self._initialized
    
    def get_ocr_engine(self) -> str | None:
        """Get the name of the OCR engine being used."""
        return self.ocr_type
    
    def set_confidence_threshold(self, threshold: float):
        """Update confidence threshold for filtering detections."""
        if 0.0 <= threshold <= 1.0:
            self.confidence_threshold = threshold
        else:
            raise ValueError("Confidence threshold must be between 0.0 and 1.0")
    
    def set_language(self, lang: str):
        """Update OCR language (requires reinitialization)."""
        if lang != self.lang:
            self.lang = lang
            print(f"Language changed to {lang}, reinitializing OCR...")
            self._initialize_ocr()

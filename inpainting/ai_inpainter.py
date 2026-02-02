"""
AI-powered inpainting using LaMa (Large Mask Inpainting).

Provides high-quality inpainting for complex backgrounds.
"""

import numpy as np
import cv2
from ocr.text_region import TextRegion


class LaMaInpainter:
    """
    LaMa AI inpainting for high-quality text removal.
    
    Note: LaMa model is loaded once at initialization for performance.
    """
    
    def __init__(self, device: str = "cuda"):
        """
        Initialize LaMa inpainter.
        
        Args:
            device: Device to use ("cuda" or "cpu")
        """
        self.device = device
        self.model = None
        self._initialized = False
        self._try_initialize()
    
    def _try_initialize(self):
        """Try to initialize LaMa model."""
        try:
            from lama_cleaner import LaMa
            
            print("Initializing LaMa inpainting model...")
            self.model = LaMa(device=self.device)
            self._initialized = True
            print("LaMa model initialized successfully")
        except ImportError:
            print("Warning: lama-cleaner not installed. AI inpainting disabled.")
            print("Install with: pip install lama-cleaner")
            self._initialized = False
        except Exception as e:
            print(f"Warning: Failed to initialize LaMa: {e}")
            print("Falling back to OpenCV inpainting")
            self._initialized = False
    
    def is_available(self) -> bool:
        """Check if LaMa inpainting is available."""
        return self._initialized and self.model is not None
    
    def inpaint(self, image: np.ndarray, mask: np.ndarray) -> np.ndarray:
        """
        Inpaint image using LaMa model.
        
        Args:
            image: Input image (RGB format, numpy array)
            mask: Binary mask (0 = keep, 255 = inpaint)
            
        Returns:
            Inpainted image (RGB format)
        """
        if not self.is_available():
            raise RuntimeError("LaMa model not initialized")
        
        try:
            # LaMa expects RGB image
            result = self.model(image, mask)
            return result
        except Exception as e:
            print(f"LaMa inpainting error: {e}")
            # Fallback to OpenCV
            return cv2.inpaint(image, mask, 3, cv2.INPAINT_TELEA)


class AdaptiveInpainter:
    """
    Adaptive inpainting that routes to appropriate method.
    
    Uses fast OpenCV for simple backgrounds, LaMa AI for complex ones.
    """
    
    def __init__(self, use_ai: bool = True):
        """
        Initialize adaptive inpainter.
        
        Args:
            use_ai: Whether to use AI inpainting when available (default: True)
        """
        self.use_ai = use_ai
        self.lama = LaMaInpainter() if use_ai else None
        self.complexity_threshold_simple = 15.0
        self.complexity_threshold_complex = 50.0
    
    def calculate_complexity(self, frame: np.ndarray, region: TextRegion) -> float:
        """Calculate background complexity."""
        x1, y1, x2, y2 = region.bbox
        h, w = frame.shape[:2]
        margin = 10
        x1 = max(0, x1 - margin)
        y1 = max(0, y1 - margin)
        x2 = min(w, x2 + margin)
        y2 = min(h, y2 + margin)
        
        region_pixels = frame[y1:y2, x1:x2]
        if region_pixels.size == 0:
            return 0.0
        
        if len(region_pixels.shape) == 3:
            gray = cv2.cvtColor(region_pixels, cv2.COLOR_RGB2GRAY)
        else:
            gray = region_pixels
        
        return float(np.std(gray))
    
    def create_mask(self, frame: np.ndarray, polygon: list[tuple[int, int]]) -> np.ndarray:
        """Create binary mask from polygon."""
        h, w = frame.shape[:2]
        mask = np.zeros((h, w), dtype=np.uint8)
        
        if len(polygon) >= 3:
            pts = np.array(polygon, dtype=np.int32)
            cv2.fillPoly(mask, [pts], 255)
        
        kernel = np.ones((3, 3), np.uint8)
        mask = cv2.dilate(mask, kernel, iterations=1)
        return mask
    
    def inpaint_regions(self, frame: np.ndarray, text_regions: list[TextRegion]) -> np.ndarray:
        """
        Inpaint text regions using adaptive method selection.
        
        Args:
            frame: Input frame (RGB format)
            text_regions: List of text regions to inpaint
            
        Returns:
            Inpainted frame (RGB format)
        """
        if not text_regions:
            return frame
        
        # Convert to BGR for OpenCV operations
        frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR) if len(frame.shape) == 3 else frame
        h, w = frame_bgr.shape[:2]
        
        # Separate regions by complexity
        simple_regions = []
        complex_regions = []
        
        for region in text_regions:
            if region.background_complexity == 0.0:
                region.background_complexity = self.calculate_complexity(frame_bgr, region)
            
            if region.background_complexity < self.complexity_threshold_simple:
                simple_regions.append(region)
            elif region.background_complexity > self.complexity_threshold_complex and self.lama and self.lama.is_available():
                complex_regions.append(region)
            else:
                simple_regions.append(region)
        
        result = frame.copy()
        
        # Process simple regions with fast OpenCV
        if simple_regions:
            simple_mask = np.zeros((h, w), dtype=np.uint8)
            for region in simple_regions:
                mask = self.create_mask(frame_bgr, region.polygon)
                simple_mask = cv2.bitwise_or(simple_mask, mask)
            
            if np.any(simple_mask):
                result_bgr = cv2.inpaint(frame_bgr, simple_mask, 3, cv2.INPAINT_TELEA)
                result = cv2.cvtColor(result_bgr, cv2.COLOR_BGR2RGB)
        
        # Process complex regions with LaMa AI
        if complex_regions and self.lama and self.lama.is_available():
            for region in complex_regions:
                mask = self.create_mask(result, region.polygon)
                if np.any(mask):
                    try:
                        result = self.lama.inpaint(result, mask)
                    except Exception as e:
                        print(f"LaMa inpainting failed for region {region.id}: {e}")
                        # Fallback to OpenCV
                        result_bgr = cv2.cvtColor(result, cv2.COLOR_RGB2BGR)
                        result_bgr = cv2.inpaint(result_bgr, mask, 3, cv2.INPAINT_TELEA)
                        result = cv2.cvtColor(result_bgr, cv2.COLOR_BGR2RGB)
        
        return result

"""
Adaptive inpainting module.

Routes to appropriate inpainting method based on background complexity.
"""

import numpy as np
import cv2
from ocr.text_region import TextRegion, InpaintingMethod


class Inpainter:
    """
    Adaptive inpainting that selects method based on background complexity.
    
    Example:
        >>> inpainter = Inpainter()
        >>> clean_frame = inpainter.inpaint_text_regions(frame, text_regions)
    """
    
    def __init__(self):
        """Initialize inpainter."""
        self.complexity_threshold_simple = 15.0  # std_dev < 15 = simple
        self.complexity_threshold_complex = 50.0  # std_dev > 50 = complex
    
    def calculate_background_complexity(self, frame: np.ndarray, region: TextRegion) -> float:
        """
        Calculate background complexity around text region.
        
        Args:
            frame: Input frame (BGR format for OpenCV)
            region: Text region to analyze
            
        Returns:
            Standard deviation of pixel values (0-100 scale)
        """
        x1, y1, x2, y2 = region.bbox
        
        # Expand region slightly for context
        h, w = frame.shape[:2]
        margin = 10
        x1 = max(0, x1 - margin)
        y1 = max(0, y1 - margin)
        x2 = min(w, x2 + margin)
        y2 = min(h, y2 + margin)
        
        # Extract region
        region_pixels = frame[y1:y2, x1:x2]
        
        if region_pixels.size == 0:
            return 0.0
        
        # Convert to grayscale if needed
        if len(region_pixels.shape) == 3:
            gray = cv2.cvtColor(region_pixels, cv2.COLOR_BGR2GRAY)
        else:
            gray = region_pixels
        
        # Calculate standard deviation
        std_dev = np.std(gray)
        
        return float(std_dev)
    
    def create_mask_from_polygon(self, frame: np.ndarray, polygon: list[tuple[int, int]]) -> np.ndarray:
        """
        Create binary mask from polygon.
        
        Args:
            frame: Input frame to get dimensions
            polygon: List of (x, y) coordinates
            
        Returns:
            Binary mask as NumPy array
        """
        h, w = frame.shape[:2]
        mask = np.zeros((h, w), dtype=np.uint8)
        
        if len(polygon) >= 3:
            pts = np.array(polygon, dtype=np.int32)
            cv2.fillPoly(mask, [pts], 255)
        
        # Dilate mask slightly to ensure complete text removal
        kernel = np.ones((3, 3), np.uint8)
        mask = cv2.dilate(mask, kernel, iterations=1)
        
        return mask
    
    def inpaint_region(self, frame: np.ndarray, mask: np.ndarray, method: InpaintingMethod) -> np.ndarray:
        """
        Inpaint a region using specified method.
        
        Args:
            frame: Input frame
            mask: Binary mask of region to inpaint
            method: Inpainting method to use
            
        Returns:
            Inpainted frame
        """
        if method == InpaintingMethod.FAST:
            # OpenCV TELEA (fast, good for simple backgrounds)
            return cv2.inpaint(frame, mask, 3, cv2.INPAINT_TELEA)
        elif method == InpaintingMethod.MEDIUM:
            # OpenCV NS (medium speed, better quality)
            return cv2.inpaint(frame, mask, 3, cv2.INPAINT_NS)
        else:
            # Default to TELEA for now (LaMa can be added in Phase 3)
            return cv2.inpaint(frame, mask, 3, cv2.INPAINT_TELEA)
    
    def inpaint_text_regions(self, frame: np.ndarray, text_regions: list[TextRegion]) -> np.ndarray:
        """
        Inpaint all text regions in frame using adaptive method selection.
        
        Args:
            frame: Input frame (RGB format)
            text_regions: List of text regions to inpaint
            
        Returns:
            Frame with text regions inpainted (RGB format)
        """
        if not text_regions:
            return frame
        
        # Convert RGB to BGR for OpenCV operations
        frame_bgr = frame.copy()
        if len(frame.shape) == 3 and frame.shape[2] == 3:
            # Assume RGB, convert to BGR for OpenCV
            frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
        
        # Create combined mask for all regions
        h, w = frame_bgr.shape[:2]
        combined_mask = np.zeros((h, w), dtype=np.uint8)
        
        # Process each region
        for region in text_regions:
            # Calculate complexity if not already set
            if region.background_complexity == 0.0:
                region.background_complexity = self.calculate_background_complexity(frame_bgr, region)
            
            # Determine method based on complexity
            if region.background_complexity < self.complexity_threshold_simple:
                region.inpainting_method = InpaintingMethod.FAST
            elif region.background_complexity > self.complexity_threshold_complex:
                region.inpainting_method = InpaintingMethod.QUALITY  # Will use TELEA for now
            else:
                region.inpainting_method = InpaintingMethod.MEDIUM
            
            # Create mask for this region
            mask = self.create_mask_from_polygon(frame_bgr, region.polygon)
            combined_mask = cv2.bitwise_or(combined_mask, mask)
        
        # Inpaint using combined mask (use fastest method for combined)
        # For Phase 2, we'll use TELEA for all (can optimize per-region in Phase 3)
        result_bgr = cv2.inpaint(frame_bgr, combined_mask, 3, cv2.INPAINT_TELEA)
        
        # Convert back to RGB
        result = cv2.cvtColor(result_bgr, cv2.COLOR_BGR2RGB)
        
        return result

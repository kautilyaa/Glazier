"""
Unit tests for inpainting functionality.
"""

import unittest
import numpy as np
import cv2
from inpainting.inpainter import Inpainter
from ocr.text_region import TextRegion, InpaintingMethod


class TestInpainter(unittest.TestCase):
    """Test cases for Inpainter."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.inpainter = Inpainter()
    
    def test_complexity_calculation(self):
        """Test background complexity calculation."""
        # Create simple background (low complexity)
        simple_frame = np.ones((100, 100, 3), dtype=np.uint8) * 128
        region = TextRegion(
            id="test",
            bbox=(10, 10, 50, 50),
            polygon=[(10, 10), (50, 10), (50, 50), (10, 50)],
            original_text="Test"
        )
        
        complexity = self.inpainter.calculate_background_complexity(simple_frame, region)
        self.assertLess(complexity, self.inpainter.complexity_threshold_simple)
        
        # Create complex background (high complexity)
        complex_frame = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        complexity = self.inpainter.calculate_background_complexity(complex_frame, region)
        self.assertGreater(complexity, self.inpainter.complexity_threshold_simple)
    
    def test_mask_creation(self):
        """Test mask creation from polygon."""
        frame = np.zeros((100, 100, 3), dtype=np.uint8)
        polygon = [(10, 10), (50, 10), (50, 50), (10, 50)]
        
        mask = self.inpainter.create_mask_from_polygon(frame, polygon)
        
        self.assertEqual(mask.shape[:2], frame.shape[:2])
        self.assertEqual(mask.dtype, np.uint8)
        # Check that mask has non-zero values in the polygon area
        self.assertGreater(np.sum(mask), 0)
    
    def test_inpainting_method_selection(self):
        """Test inpainting method selection based on complexity."""
        frame = np.ones((100, 100, 3), dtype=np.uint8) * 128
        region = TextRegion(
            id="test",
            bbox=(10, 10, 50, 50),
            polygon=[(10, 10), (50, 10), (50, 50), (10, 50)],
            original_text="Test"
        )
        
        # Simple background should use FAST method
        region.background_complexity = 10.0
        self.inpainter.inpaint_text_regions(frame, [region])
        self.assertEqual(region.inpainting_method, InpaintingMethod.FAST)
        
        # Complex background should use QUALITY method
        region.background_complexity = 60.0
        self.inpainter.inpaint_text_regions(frame, [region])
        self.assertEqual(region.inpainting_method, InpaintingMethod.QUALITY)
    
    def test_inpaint_empty_regions(self):
        """Test inpainting with no regions."""
        frame = np.ones((100, 100, 3), dtype=np.uint8) * 128
        result = self.inpainter.inpaint_text_regions(frame, [])
        np.testing.assert_array_equal(result, frame)
    
    def test_inpaint_region(self):
        """Test inpainting a single region."""
        frame = np.ones((100, 100, 3), dtype=np.uint8) * 128
        region = TextRegion(
            id="test",
            bbox=(10, 10, 50, 50),
            polygon=[(10, 10), (50, 10), (50, 50), (10, 50)],
            original_text="Test"
        )
        
        result = self.inpainter.inpaint_text_regions(frame, [region])
        
        # Result should have same shape
        self.assertEqual(result.shape, frame.shape)
        # Result should be RGB
        self.assertEqual(len(result.shape), 3)
        self.assertEqual(result.shape[2], 3)


if __name__ == '__main__':
    unittest.main()

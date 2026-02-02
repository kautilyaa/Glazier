"""
Unit tests for OCR text detection.
"""

import unittest
import numpy as np
from ocr.text_detector import TextDetector
from ocr.text_region import TextRegion


class TestTextDetector(unittest.TestCase):
    """Test cases for TextDetector."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Use CPU for tests to avoid GPU requirements
        self.detector = TextDetector(use_gpu=False, lang='en', confidence_threshold=0.6)
    
    def test_initialization(self):
        """Test detector initialization."""
        self.assertTrue(self.detector.is_initialized())
        self.assertEqual(self.detector.confidence_threshold, 0.6)
    
    def test_confidence_threshold_update(self):
        """Test confidence threshold can be updated."""
        self.detector.set_confidence_threshold(0.8)
        self.assertEqual(self.detector.confidence_threshold, 0.8)
        
        # Test invalid threshold
        with self.assertRaises(ValueError):
            self.detector.set_confidence_threshold(1.5)
    
    def test_detect_text_empty_frame(self):
        """Test detection on empty frame."""
        empty_frame = np.zeros((100, 100, 3), dtype=np.uint8)
        regions = self.detector.detect_text(empty_frame)
        self.assertEqual(len(regions), 0)
    
    def test_confidence_filtering(self):
        """Test that low confidence detections are filtered."""
        # Create a test frame (would need actual text for real test)
        test_frame = np.ones((200, 200, 3), dtype=np.uint8) * 255
        regions = self.detector.detect_text(test_frame)
        
        # All returned regions should meet confidence threshold
        for region in regions:
            self.assertGreaterEqual(region.confidence, self.detector.confidence_threshold)


class TestTextRegion(unittest.TestCase):
    """Test cases for TextRegion."""
    
    def test_text_region_creation(self):
        """Test TextRegion creation."""
        region = TextRegion(
            id="test_1",
            bbox=(10, 20, 100, 50),
            polygon=[(10, 20), (100, 20), (100, 50), (10, 50)],
            original_text="Test",
            confidence=0.9
        )
        
        self.assertEqual(region.id, "test_1")
        self.assertEqual(region.bbox, (10, 20, 100, 50))
        self.assertEqual(region.original_text, "Test")
        self.assertEqual(region.confidence, 0.9)
    
    def test_text_region_validation(self):
        """Test TextRegion validation."""
        # Invalid confidence
        with self.assertRaises(ValueError):
            TextRegion(
                id="test",
                bbox=(0, 0, 10, 10),
                polygon=[],
                original_text="Test",
                confidence=1.5  # Invalid
            )
        
        # Invalid bbox
        with self.assertRaises(ValueError):
            TextRegion(
                id="test",
                bbox=(0, 0, 10),  # Missing one coordinate
                polygon=[],
                original_text="Test"
            )
    
    def test_polygon_auto_generation(self):
        """Test polygon is auto-generated from bbox if not provided."""
        region = TextRegion(
            id="test",
            bbox=(0, 0, 10, 10),
            polygon=[],
            original_text="Test"
        )
        
        self.assertEqual(len(region.polygon), 4)
        self.assertEqual(region.polygon[0], (0, 0))
        self.assertEqual(region.polygon[2], (10, 10))


if __name__ == '__main__':
    unittest.main()

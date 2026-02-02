"""
Unit tests for text processing utilities.
"""

import unittest
from utils.text_processor import (
    detect_mixed_content,
    restore_mixed_content,
    handle_translation_length_mismatch,
    calculate_text_rotation,
    detect_overlapping_regions
)
from ocr.text_region import TextRegion


class TestTextProcessor(unittest.TestCase):
    """Test cases for text processing utilities."""
    
    def test_detect_mixed_content_urls(self):
        """Test detection of URLs in text."""
        text = "Visit https://example.com for more info"
        processed, placeholders = detect_mixed_content(text)
        
        self.assertIn("__url_", processed)
        self.assertGreater(len(placeholders), 0)
    
    def test_detect_mixed_content_file_extensions(self):
        """Test detection of file extensions."""
        text = "Download file.docx now"
        processed, placeholders = detect_mixed_content(text)
        
        self.assertIn("__extension_", processed)
    
    def test_restore_mixed_content(self):
        """Test restoration of preserved elements."""
        text = "Visit __url_0__ for file __extension_1__"
        placeholders = [("__url_0__", "https://example.com"), ("__extension_1__", ".docx")]
        
        restored = restore_mixed_content(text, placeholders)
        self.assertIn("https://example.com", restored)
        self.assertIn(".docx", restored)
    
    def test_handle_translation_length_mismatch_longer(self):
        """Test handling when translation is longer."""
        original = "OK"
        translated = "De acuerdo"  # Much longer
        max_width = 100
        font_size = 20
        
        adjusted_text, adjusted_size = handle_translation_length_mismatch(
            original, translated, max_width, font_size
        )
        
        # Font size should be reduced
        self.assertLess(adjusted_size, font_size)
        self.assertGreaterEqual(adjusted_size, int(font_size * 0.7))
    
    def test_handle_translation_length_mismatch_shorter(self):
        """Test handling when translation is shorter."""
        original = "Hello World"
        translated = "Hi"  # Much shorter
        max_width = 100
        font_size = 12
        
        adjusted_text, adjusted_size = handle_translation_length_mismatch(
            original, translated, max_width, font_size
        )
        
        # Font size can be slightly increased
        self.assertLessEqual(adjusted_size, int(font_size * 1.1))
    
    def test_calculate_text_rotation(self):
        """Test text rotation calculation."""
        # Horizontal text
        polygon = [(0, 0), (10, 0), (10, 5), (0, 5)]
        angle = calculate_text_rotation(polygon)
        self.assertAlmostEqual(angle, 0.0, places=1)
        
        # Vertical text
        polygon = [(0, 0), (0, 10), (5, 10), (5, 0)]
        angle = calculate_text_rotation(polygon)
        # Should be close to 90 or -90
        self.assertGreater(abs(angle), 45)
    
    def test_detect_overlapping_regions(self):
        """Test overlapping region detection."""
        regions = [
            TextRegion(
                id="1",
                bbox=(10, 10, 50, 50),
                polygon=[(10, 10), (50, 10), (50, 50), (10, 50)],
                original_text="Text 1"
            ),
            TextRegion(
                id="2",
                bbox=(40, 40, 80, 80),  # Overlaps with region 1
                polygon=[(40, 40), (80, 40), (80, 80), (40, 80)],
                original_text="Text 2"
            ),
            TextRegion(
                id="3",
                bbox=(100, 100, 150, 150),  # No overlap
                polygon=[(100, 100), (150, 100), (150, 150), (100, 150)],
                original_text="Text 3"
            )
        ]
        
        overlapping = detect_overlapping_regions(regions, overlap_threshold=0.3)
        
        # Should find at least one overlapping group
        self.assertGreater(len(overlapping), 0)


if __name__ == '__main__':
    unittest.main()

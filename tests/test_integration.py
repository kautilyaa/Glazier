"""
Integration tests for the full pipeline.
"""

import unittest
import numpy as np
from capture.screen_capture import ScreenCapture
from ocr.text_detector import TextDetector
from translation.translator import Translator
from inpainting.inpainter import Inpainter
from rendering.text_renderer import TextRenderer
from ocr.text_region import TextRegion


class TestIntegration(unittest.TestCase):
    """Integration tests for full pipeline."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Use CPU for tests
        self.detector = TextDetector(use_gpu=False, lang='en', confidence_threshold=0.6)
        self.translator = Translator(target_lang="es", cache_size=100)
        self.inpainter = Inpainter()
        self.renderer = TextRenderer()
    
    def test_full_pipeline_synthetic(self):
        """Test full pipeline with synthetic frame."""
        # Create synthetic frame with text-like pattern
        frame = np.ones((200, 400, 3), dtype=np.uint8) * 255
        
        # Run OCR (may not detect anything on synthetic frame, but should not crash)
        try:
            regions = self.detector.detect_text(frame)
        except Exception as e:
            self.fail(f"OCR failed: {e}")
        
        # If regions found, test translation
        if regions:
            translations = {}
            for region in regions:
                try:
                    translated = self.translator.translate(
                        region.original_text,
                        source_lang=region.detected_language
                    )
                    translations[region.id] = translated
                except Exception as e:
                    self.fail(f"Translation failed: {e}")
            
            # Test inpainting
            try:
                inpainted = self.inpainter.inpaint_text_regions(frame, regions)
                self.assertEqual(inpainted.shape, frame.shape)
            except Exception as e:
                self.fail(f"Inpainting failed: {e}")
            
            # Test rendering
            try:
                rendered = self.renderer.render_text(frame, regions, translations)
                self.assertEqual(rendered.shape[:2], frame.shape[:2])
            except Exception as e:
                self.fail(f"Rendering failed: {e}")
    
    def test_pipeline_with_mock_regions(self):
        """Test pipeline with mock text regions."""
        frame = np.ones((200, 400, 3), dtype=np.uint8) * 128
        
        # Create mock regions
        regions = [
            TextRegion(
                id="test1",
                bbox=(10, 10, 100, 40),
                polygon=[(10, 10), (100, 10), (100, 40), (10, 40)],
                original_text="Hello",
                confidence=0.9
            ),
            TextRegion(
                id="test2",
                bbox=(10, 50, 150, 80),
                polygon=[(10, 50), (150, 50), (150, 80), (10, 80)],
                original_text="World",
                confidence=0.85
            )
        ]
        
        # Test translation
        translations = {}
        for region in regions:
            translated = self.translator.translate(region.original_text, "en")
            translations[region.id] = translated
        
        self.assertEqual(len(translations), 2)
        
        # Test inpainting
        inpainted = self.inpainter.inpaint_text_regions(frame, regions)
        self.assertEqual(inpainted.shape, frame.shape)
        
        # Test rendering
        rendered = self.renderer.render_text(inpainted, regions, translations)
        self.assertEqual(rendered.shape[:2], frame.shape[:2])


if __name__ == '__main__':
    unittest.main()

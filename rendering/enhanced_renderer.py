"""
Enhanced text renderer with quality improvements.

Handles rotation, better contrast, font matching, and edge cases.
"""

import numpy as np
import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from ocr.text_region import TextRegion
from utils.text_processor import (
    detect_mixed_content,
    restore_mixed_content,
    handle_translation_length_mismatch,
    calculate_text_rotation
)


class EnhancedTextRenderer:
    """
    Enhanced text renderer with quality improvements.
    
    Features:
    - Better contrast calculation
    - Rotation support
    - Font size adaptation for length mismatches
    - Mixed content preservation
    - Better text wrapping
    """
    
    def __init__(self):
        """Initialize enhanced renderer."""
        self.font_cache = {}
        self._init_font_paths()
    
    def _init_font_paths(self):
        """Initialize system font paths."""
        import platform
        system = platform.system()
        
        if system == "Darwin":  # macOS
            self.font_paths = [
                "/System/Library/Fonts/Helvetica.ttc",
                "/System/Library/Fonts/Arial.ttf",
                "/Library/Fonts/Arial.ttf",
            ]
        elif system == "Windows":
            self.font_paths = [
                "C:/Windows/Fonts/arial.ttf",
                "C:/Windows/Fonts/calibri.ttf",
                "C:/Windows/Fonts/helvetica.ttf",
            ]
        else:  # Linux
            self.font_paths = [
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            ]
    
    def _get_font(self, size: int, bold: bool = False, italic: bool = False):
        """Get font with caching."""
        size = max(1, size)  # PIL can raise division by zero for size 0
        cache_key = (size, bold, italic)
        if cache_key in self.font_cache:
            return self.font_cache[cache_key]
        
        font = None
        for font_path in self.font_paths:
            try:
                font = ImageFont.truetype(font_path, size)
                break
            except:
                continue
        
        if font is None:
            font = ImageFont.load_default()
        
        self.font_cache[cache_key] = font
        return font
    
    def _calculate_optimal_font_size(
        self,
        bbox: tuple[int, int, int, int],
        text: str,
        original_text: str | None = None
    ) -> int:
        """Calculate optimal font size with length mismatch handling."""
        x1, y1, x2, y2 = bbox
        box_height = max(1, y2 - y1)
        box_width = max(1, x2 - x1)
        
        # Start with 70% of box height
        font_size = int(box_height * 0.7)
        font_size = max(10, font_size)
        
        # Handle translation length mismatch
        if original_text:
            text, font_size = handle_translation_length_mismatch(
                original_text, text, box_width, font_size
            )
        
        # Verify it fits in width (avoid division by zero when len(text) == 0)
        if len(text) > 0:
            test_font = self._get_font(font_size)
            estimated_width = len(text) * font_size * 0.6
            if box_width > 0 and estimated_width > box_width * 0.9:
                font_size = int((box_width * 0.9) / (len(text) * 0.6))
                font_size = max(8, font_size)
        
        return max(1, font_size)
    
    def _calculate_contrast_color(
        self,
        frame: np.ndarray,
        bbox: tuple[int, int, int, int],
        sample_size: int = 5
    ) -> tuple[int, int, int]:
        """
        Calculate optimal text color with better contrast.
        
        Uses WCAG contrast ratio calculation.
        """
        x1, y1, x2, y2 = bbox
        h, w = frame.shape[:2]
        
        # Ensure bounds
        x1 = max(0, min(x1, w))
        y1 = max(0, min(y1, h))
        x2 = max(0, min(x2, w))
        y2 = max(0, min(y2, h))
        
        if x2 <= x1 or y2 <= y1:
            return (255, 255, 255)  # Default white
        
        # Sample region (use inpainted area if available)
        region = frame[y1:y2, x1:x2]
        
        if region.size == 0:
            return (255, 255, 255)
        
        # Calculate average color
        if len(region.shape) == 3:
            avg_color = np.mean(region, axis=(0, 1))
        else:
            avg_color = np.array([np.mean(region), np.mean(region), np.mean(region)])
        
        # Calculate relative luminance (WCAG formula)
        def relative_luminance(rgb):
            r, g, b = rgb / 255.0
            r = r / 12.92 if r <= 0.03928 else ((r + 0.055) / 1.055) ** 2.4
            g = g / 12.92 if g <= 0.03928 else ((g + 0.055) / 1.055) ** 2.4
            b = b / 12.92 if b <= 0.03928 else ((b + 0.055) / 1.055) ** 2.4
            return 0.2126 * r + 0.7152 * g + 0.0722 * b
        
        bg_luminance = relative_luminance(avg_color)
        
        # Calculate contrast for black and white
        black_lum = 0.0
        white_lum = 1.0
        
        def contrast_ratio(lum1, lum2):
            lighter = max(lum1, lum2)
            darker = min(lum1, lum2)
            return (lighter + 0.05) / (darker + 0.05)
        
        black_contrast = contrast_ratio(bg_luminance, black_lum)
        white_contrast = contrast_ratio(white_lum, bg_luminance)
        
        # Choose color with better contrast (WCAG AA requires 4.5:1)
        if black_contrast >= white_contrast and black_contrast >= 4.5:
            return (0, 0, 0)  # Black
        elif white_contrast >= 4.5:
            return (255, 255, 255)  # White
        else:
            # Low contrast - use whichever is better
            return (0, 0, 0) if black_contrast >= white_contrast else (255, 255, 255)
    
    def _safe_getbbox(self, font: ImageFont.FreeTypeFont, text: str) -> tuple[int, int, int, int] | None:
        """Get font bbox; return None if PIL raises (e.g. division by zero)."""
        try:
            return font.getbbox(text)
        except (OSError, ZeroDivisionError):
            return None

    def _wrap_text_advanced(
        self,
        text: str,
        max_width: int,
        max_height: int,
        font: ImageFont.FreeTypeFont
    ) -> list[str]:
        """Advanced text wrapping with height constraints."""
        if max_width <= 0 or max_height <= 0:
            return [text] if text else []
        if not text:
            return []
        words = text.split()
        lines = []
        current_line = []

        for word in words:
            test_line = ' '.join(current_line + [word])
            bbox = self._safe_getbbox(font, test_line)
            if bbox is None:
                # PIL getbbox failed (e.g. division by zero) - fall back to simple wrap
                return self._wrap_text_simple(text, max_width)
            width = bbox[2] - bbox[0]
            height = bbox[3] - bbox[1]
            if height <= 0:
                height = 1

            # Check width
            if width <= max_width or not current_line:
                # Check if adding this line would exceed height
                test_lines = lines + [test_line]
                total_height = len(test_lines) * height
                
                if total_height <= max_height:
                    current_line.append(word)
                else:
                    # Start new line if current line exists
                    if current_line:
                        lines.append(' '.join(current_line))
                        current_line = [word]
                    else:
                        # Single word too long - truncate or hyphenate
                        if width > max_width:
                            # Try to break word
                            if len(word) > 10:
                                mid = len(word) // 2
                                current_line.append(word[:mid] + '-')
                                lines.append(' '.join(current_line))
                                current_line = [word[mid:]]
                            else:
                                current_line.append(word)
                        else:
                            current_line.append(word)
            else:
                lines.append(' '.join(current_line))
                current_line = [word]
        
        if current_line:
            lines.append(' '.join(current_line))
        
        return lines

    def _wrap_text_simple(self, text: str, max_width: int) -> list[str]:
        """Fallback wrap when font.getbbox fails: split by approximate chars per line."""
        if not text:
            return []
        if max_width <= 0:
            return [text]
        # Rough chars per line (avoid measuring)
        chars_per_line = max(1, max_width // 6)
        words = text.split()
        lines = []
        current = []
        current_len = 0
        for w in words:
            need = len(w) + (1 if current else 0)
            if current_len + need > chars_per_line and current:
                lines.append(' '.join(current))
                current = [w]
                current_len = len(w)
            else:
                current.append(w)
                current_len += need
        if current:
            lines.append(' '.join(current))
        return lines
    
    def _draw_text_with_rotation(
        self,
        draw: ImageDraw.Draw,
        text: str,
        position: tuple[int, int],
        font: ImageFont.FreeTypeFont,
        fill: tuple[int, int, int],
        angle: float = 0.0,
        pil_image: Image.Image | None = None
    ):
        """Draw text with rotation support. Swallows PIL OSError/ZeroDivisionError (e.g. font size 0)."""

        def _safe_draw_text(d, pos, txt, fnt, fll):
            try:
                d.text(pos, txt, font=fnt, fill=fll)
            except (OSError, ZeroDivisionError):
                pass  # Skip this text if PIL fails (e.g. division by zero in getmask2)

        if abs(angle) < 1.0:  # Nearly horizontal
            stroke_color = (0, 0, 0) if fill == (255, 255, 255) else (255, 255, 255)
            for adj in [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]:
                _safe_draw_text(
                    draw,
                    (position[0] + adj[0], position[1] + adj[1]),
                    text, font, stroke_color
                )
            _safe_draw_text(draw, position, text, font, fill)
        else:
            if pil_image is None:
                _safe_draw_text(draw, position, text, font, fill)
                return
            bbox = self._safe_getbbox(font, text)
            if bbox is None:
                _safe_draw_text(draw, position, text, font, fill)
                return
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            if text_width <= 0 or text_height <= 0:
                _safe_draw_text(draw, position, text, font, fill)
                return
            try:
                temp_img = Image.new('RGBA', (text_width + 20, text_height + 20), (0, 0, 0, 0))
                temp_draw = ImageDraw.Draw(temp_img)
                _safe_draw_text(temp_draw, (10, 10), text, font, fill)
                rotated = temp_img.rotate(angle, expand=True, fillcolor=(0, 0, 0, 0))
                x, y = position
                pil_image.paste(rotated, (x - rotated.width // 2, y - rotated.height // 2), rotated)
            except (OSError, ZeroDivisionError):
                _safe_draw_text(draw, position, text, font, fill)
    
    def render_text(
        self,
        frame: np.ndarray,
        text_regions: list[TextRegion],
        translations: dict
    ) -> np.ndarray:
        """
        Render translated text with enhanced quality.
        
        Args:
            frame: Input frame (RGB format)
            text_regions: List of text regions
            translations: Dictionary mapping region.id to translated text
            
        Returns:
            Frame with text rendered
        """
        # Ensure frame is RGB
        if len(frame.shape) == 3:
            if frame.shape[2] == 4:
                frame = frame[:, :, :3]
        
        pil_image = Image.fromarray(frame.astype(np.uint8))
        draw = ImageDraw.Draw(pil_image)
        
        for region in text_regions:
            if region.id not in translations:
                continue
            
            # Skip low confidence regions (show original)
            if region.confidence < 0.6:
                continue  # Or could show with visual indicator
            
            translated_text = translations[region.id]
            original_text = region.original_text
            x1, y1, x2, y2 = region.bbox
            
            # Handle mixed content (preserve URLs, file extensions, etc.)
            processed_text, placeholders = detect_mixed_content(translated_text)
            # For now, use processed text (can enhance to translate then restore)
            text_to_render = translated_text
            
            # Calculate rotation angle
            rotation_angle = calculate_text_rotation(region.polygon)
            
            # Calculate optimal font size
            font_size = self._calculate_optimal_font_size(
                region.bbox, text_to_render, original_text
            )
            font = self._get_font(font_size)
            
            # Calculate optimal text color
            text_color = self._calculate_contrast_color(frame, region.bbox)
            
            # Calculate text position (guard against degenerate bbox)
            box_width = max(1, x2 - x1)
            box_height = max(1, y2 - y1)
            
            # Wrap text
            max_text_width = max(1, int(box_width * 0.9))
            max_text_height = max(1, int(box_height * 0.9))
            lines = self._wrap_text_advanced(text_to_render, max_text_width, max_text_height, font)
            
            # Calculate line height (fallback if getbbox fails)
            line_bbox = self._safe_getbbox(font, "Ag")
            line_height = (line_bbox[3] - line_bbox[1]) if line_bbox and line_bbox[3] > line_bbox[1] else max(12, font_size)
            
            # Calculate starting position (centered)
            total_text_height = len(lines) * line_height
            start_y = y1 + (box_height - total_text_height) // 2
            
            # Draw each line
            for i, line in enumerate(lines):
                line_bbox = self._safe_getbbox(font, line)
                if line_bbox and line_bbox[2] > line_bbox[0]:
                    text_width = line_bbox[2] - line_bbox[0]
                else:
                    text_width = max(1, len(line) * 6)  # fallback
                text_x = x1 + (box_width - text_width) // 2
                text_y = start_y + i * line_height
                
                # Draw with rotation support
                self._draw_text_with_rotation(
                    draw, line, (text_x, text_y), font, text_color, rotation_angle, pil_image
                )
        
        return np.array(pil_image)

"""
Text rendering module using PIL.

Renders translated text with appropriate font, size, and styling.
"""

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from ocr.text_region import TextRegion


class TextRenderer:
    """
    Renders translated text onto frames with proper styling.
    
    Example:
        >>> renderer = TextRenderer()
        >>> frame_with_text = renderer.render_text(frame, regions_with_translations)
    """
    
    def __init__(self):
        """Initialize text renderer."""
        self.font_cache: dict[tuple[int, bool], ImageFont.FreeTypeFont] = {}
        self.default_fonts = ['Arial', 'Calibri', 'Helvetica', 'sans-serif']
    
    def _get_font(self, size: int, bold: bool = False):
        """
        Get font with caching.
        
        Args:
            size: Font size in pixels
            bold: Whether to use bold font
            
        Returns:
            PIL Font object
        """
        cache_key = (size, bold)
        if cache_key in self.font_cache:
            return self.font_cache[cache_key]
        
        # Try to load system font
        font = None
        
        # Try common system font paths
        import platform
        system = platform.system()
        
        if system == "Darwin":  # macOS
            font_paths = [
                "/System/Library/Fonts/Helvetica.ttc",
                "/Library/Fonts/Arial.ttf",
            ]
        elif system == "Windows":
            font_paths = [
                "C:/Windows/Fonts/arial.ttf",
                "C:/Windows/Fonts/calibri.ttf",
            ]
        else:  # Linux
            font_paths = [
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            ]
        
        for font_path in font_paths:
            try:
                font = ImageFont.truetype(font_path, size)
                break
            except:
                continue
        
        # Fallback to default font
        if font is None:
            try:
                font = ImageFont.load_default()
            except:
                # Last resort: create a basic font
                font = ImageFont.load_default()
        
        self.font_cache[cache_key] = font
        return font
    
    def _calculate_font_size(self, bbox: tuple[int, int, int, int], text: str) -> int:
        """
        Calculate appropriate font size based on bounding box.
        
        Args:
            bbox: Bounding box (x1, y1, x2, y2)
            text: Text to render
            
        Returns:
            Font size in pixels
        """
        x1, y1, x2, y2 = bbox
        box_height = y2 - y1
        box_width = x2 - x1
        
        # Start with 70% of box height
        font_size = int(box_height * 0.7)
        
        # Ensure minimum size
        font_size = max(10, font_size)
        
        # Check if text fits in width (rough estimate)
        # Average character width is about 0.6 * font_size
        estimated_width = len(text) * font_size * 0.6
        if estimated_width > box_width * 0.9:
            # Reduce font size to fit
            font_size = int((box_width * 0.9) / (len(text) * 0.6))
            font_size = max(8, font_size)  # Minimum readable size
        
        return font_size
    
    def _determine_text_color(self, frame: np.ndarray, bbox: tuple[int, int, int, int]) -> tuple[int, int, int]:
        """
        Determine text color based on background luminance.
        
        Args:
            frame: Input frame
            bbox: Bounding box region
            
        Returns:
            RGB color tuple (0-255)
        """
        x1, y1, x2, y2 = bbox
        h, w = frame.shape[:2]
        
        # Ensure bounds
        x1 = max(0, min(x1, w))
        y1 = max(0, min(y1, h))
        x2 = max(0, min(x2, w))
        y2 = max(0, min(y2, h))
        
        if x2 <= x1 or y2 <= y1:
            return (255, 255, 255)  # Default to white
        
        # Extract region
        region = frame[y1:y2, x1:x2]
        
        if region.size == 0:
            return (255, 255, 255)
        
        # Calculate average luminance
        if len(region.shape) == 3:
            # RGB image
            gray = np.mean(region, axis=2)
        else:
            gray = region
        
        avg_luminance = np.mean(gray)
        
        # Use black text on light backgrounds, white on dark
        if avg_luminance > 128:
            return (0, 0, 0)  # Black
        else:
            return (255, 255, 255)  # White
    
    def _wrap_text(self, text: str, max_width: int, font: ImageFont.FreeTypeFont) -> list[str]:
        """
        Wrap text to fit within max width.
        
        Args:
            text: Text to wrap
            max_width: Maximum width in pixels
            font: Font to use for measurement
            
        Returns:
            List of text lines
        """
        words = text.split()
        lines = []
        current_line = []
        
        for word in words:
            test_line = ' '.join(current_line + [word])
            bbox = font.getbbox(test_line)
            width = bbox[2] - bbox[0]
            
            if width <= max_width or not current_line:
                current_line.append(word)
            else:
                lines.append(' '.join(current_line))
                current_line = [word]
        
        if current_line:
            lines.append(' '.join(current_line))
        
        return lines
    
    def render_text(self, frame: np.ndarray, text_regions: list[TextRegion], translations: dict) -> np.ndarray:
        """
        Render translated text onto frame.
        
        Args:
            frame: Input frame (will be modified)
            text_regions: List of text regions
            translations: Dictionary mapping region.id to translated text
            
        Returns:
            Frame with text rendered
        """
        # Ensure frame is RGB (not RGBA or BGR)
        if len(frame.shape) == 3:
            if frame.shape[2] == 4:
                # RGBA to RGB
                frame = frame[:, :, :3]
            elif frame.shape[2] == 3:
                # Assume RGB (OpenCV uses BGR, but we'll handle conversion if needed)
                pass
        
        # Convert numpy array to PIL Image
        pil_image = Image.fromarray(frame.astype(np.uint8))
        draw = ImageDraw.Draw(pil_image)
        
        for region in text_regions:
            if region.id not in translations:
                continue
            
            translated_text = translations[region.id]
            x1, y1, x2, y2 = region.bbox
            
            # Calculate font size
            font_size = self._calculate_font_size(region.bbox, translated_text)
            font = self._get_font(font_size)
            
            # Determine text color
            text_color = self._determine_text_color(frame, region.bbox)
            
            # Calculate text position (centered in bounding box)
            box_width = x2 - x1
            box_height = y2 - y1
            
            # Wrap text if needed
            max_text_width = int(box_width * 0.9)
            lines = self._wrap_text(translated_text, max_text_width, font)
            
            # Calculate line height
            bbox = font.getbbox("Ag")
            line_height = bbox[3] - bbox[1]
            
            # Calculate starting Y position (center vertically)
            total_text_height = len(lines) * line_height
            start_y = y1 + (box_height - total_text_height) // 2
            
            # Draw each line
            for i, line in enumerate(lines):
                # Measure text width for centering
                bbox = font.getbbox(line)
                text_width = bbox[2] - bbox[0]
                text_x = x1 + (box_width - text_width) // 2
                text_y = start_y + i * line_height
                
                # Draw text with slight stroke for readability
                # Draw stroke (outline)
                for adj in [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]:
                    draw.text(
                        (text_x + adj[0], text_y + adj[1]),
                        line,
                        font=font,
                        fill=(0, 0, 0) if text_color == (255, 255, 255) else (255, 255, 255)
                    )
                
                # Draw main text
                draw.text(
                    (text_x, text_y),
                    line,
                    font=font,
                    fill=text_color
                )
        
        # Convert back to numpy array (RGB format)
        result = np.array(pil_image)
        return result

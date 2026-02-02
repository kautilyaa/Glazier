"""
Simple bounding box display for Phase 1 proof of concept.

This module draws bounding boxes and text on detected regions.
"""

import numpy as np
import cv2
from ocr.text_region import TextRegion


def draw_bounding_boxes(frame: np.ndarray, text_regions: list[TextRegion]) -> np.ndarray:
    """
    Draw bounding boxes and text on frame.
    
    Args:
        frame: Input frame as NumPy array (RGBA or RGB)
        text_regions: List of detected text regions
        
    Returns:
        Frame with bounding boxes and text annotations drawn
    """
    # Create a copy to avoid modifying original
    output_frame = frame.copy()
    
    # Convert RGBA to RGB if needed (OpenCV uses BGR)
    if output_frame.shape[2] == 4:
        output_frame = cv2.cvtColor(output_frame[:, :, :3], cv2.COLOR_RGB2BGR)
    else:
        output_frame = cv2.cvtColor(output_frame, cv2.COLOR_RGB2BGR)
    
    for region in text_regions:
        x1, y1, x2, y2 = region.bbox
        
        # Determine box color based on confidence
        if region.confidence >= 0.8:
            color = (0, 255, 0)  # Green - high confidence
        elif region.confidence >= 0.6:
            color = (0, 255, 255)  # Yellow - medium confidence
        else:
            color = (0, 0, 255)  # Red - low confidence
        
        # Draw bounding box
        cv2.rectangle(output_frame, (x1, y1), (x2, y2), color, 2)
        
        # Draw polygon outline (more precise)
        if len(region.polygon) >= 3:
            pts = np.array(region.polygon, dtype=np.int32)
            cv2.polylines(output_frame, [pts], isClosed=True, color=color, thickness=1)
        
        # Prepare text label
        # Add hardcoded translation for Phase 1
        translated_text = f"{region.original_text} [TRANSLATED]"
        
        # Calculate text size for background
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 0.5
        thickness = 1
        (text_width, text_height), baseline = cv2.getTextSize(
            translated_text, font, font_scale, thickness
        )
        
        # Draw text background
        text_x = x1
        text_y = y1 - 10 if y1 > 20 else y2 + text_height + 10
        
        cv2.rectangle(
            output_frame,
            (text_x - 2, text_y - text_height - 2),
            (text_x + text_width + 2, text_y + baseline + 2),
            (0, 0, 0),
            -1
        )
        
        # Draw text
        cv2.putText(
            output_frame,
            translated_text,
            (text_x, text_y),
            font,
            font_scale,
            (255, 255, 255),
            thickness,
            cv2.LINE_AA
        )
        
        # Draw confidence score
        confidence_text = f"{region.confidence:.2f}"
        cv2.putText(
            output_frame,
            confidence_text,
            (x2 - 50, y1 + 15),
            font,
            0.4,
            color,
            1,
            cv2.LINE_AA
        )
    
    # Convert back to RGB for display
    output_frame = cv2.cvtColor(output_frame, cv2.COLOR_BGR2RGB)
    
    return output_frame

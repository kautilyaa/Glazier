"""
Text processing utilities for handling edge cases.
"""

import re
import math


def detect_mixed_content(text: str) -> tuple[str, list[tuple[int, int, str]]]:
    """
    Detect and separate mixed content (URLs, file extensions, code, numbers).
    
    Args:
        text: Input text that may contain mixed content
        
    Returns:
        Tuple of (cleaned_text, preserved_elements)
        preserved_elements: List of (start, end, content) tuples
    """
    preserved = []
    cleaned = text
    
    # Pattern for URLs
    url_pattern = r'https?://[^\s]+|www\.[^\s]+'
    # Pattern for file extensions
    file_ext_pattern = r'\.[a-zA-Z0-9]{2,4}(?:\s|$)'
    # Pattern for code-like content (alphanumeric with dots/dashes)
    code_pattern = r'\b[a-zA-Z0-9]+(?:\.[a-zA-Z0-9]+)+\b'
    # Pattern for numbers
    number_pattern = r'\b\d+(?:\.\d+)?%?\b'
    
    # Find all matches
    all_matches = []
    
    for pattern, pattern_type in [
        (url_pattern, 'url'),
        (file_ext_pattern, 'extension'),
        (code_pattern, 'code'),
        (number_pattern, 'number')
    ]:
        for match in re.finditer(pattern, text):
            all_matches.append((match.start(), match.end(), match.group(), pattern_type))
    
    # Sort by position and merge overlapping
    all_matches.sort(key=lambda x: x[0])
    
    # Remove overlaps (keep first)
    non_overlapping = []
    last_end = 0
    for start, end, content, pattern_type in all_matches:
        if start >= last_end:
            non_overlapping.append((start, end, content, pattern_type))
            last_end = end
    
    # Replace with placeholders
    result_text = text
    offset = 0
    placeholders = []
    
    for start, end, content, pattern_type in reversed(non_overlapping):
        placeholder = f"__{pattern_type}_{len(placeholders)}__"
        placeholders.append((placeholder, content))
        result_text = result_text[:start] + placeholder + result_text[end:]
    
    return result_text, placeholders


def restore_mixed_content(text: str, placeholders: list[tuple[str, str]]) -> str:
    """
    Restore preserved elements after translation.
    
    Args:
        text: Translated text with placeholders
        placeholders: List of (placeholder, original_content) tuples
        
    Returns:
        Text with placeholders replaced by original content
    """
    result = text
    for placeholder, original in placeholders:
        result = result.replace(placeholder, original)
    return result


def handle_translation_length_mismatch(
    original_text: str,
    translated_text: str,
    max_width: int,
    font_size: int
) -> tuple[str, int]:
    """
    Handle cases where translation is much longer/shorter than original.
    
    Args:
        original_text: Original text
        translated_text: Translated text
        max_width: Maximum available width
        font_size: Current font size
        
    Returns:
        Tuple of (adjusted_text, adjusted_font_size)
    """
    # Calculate length ratio
    original_len = len(original_text)
    translated_len = len(translated_text)
    
    if translated_len == 0:
        return original_text, font_size
    if original_len == 0:
        return translated_text, font_size
    
    length_ratio = translated_len / original_len
    
    # If translation is much longer, reduce font size (max 30% reduction)
    if length_ratio > 1.5:
        reduction_factor = min(0.7, 1.0 / length_ratio)
        new_font_size = max(int(font_size * reduction_factor), int(font_size * 0.7))
        
        # If still too long, try abbreviating
        if new_font_size < font_size * 0.7:
            # Try to abbreviate common words
            abbreviations = {
                'the': 'the',
                'and': '&',
                'with': 'w/',
                'without': 'w/o',
            }
            abbreviated = translated_text
            for full, abbrev in abbreviations.items():
                abbreviated = abbreviated.replace(f' {full} ', f' {abbrev} ')
            
            if len(abbreviated) < len(translated_text):
                return abbreviated, new_font_size
        
        return translated_text, new_font_size
    
    # If translation is much shorter, can increase font size slightly
    elif length_ratio < 0.7:
        increase_factor = min(1.1, 1.0 / length_ratio)
        new_font_size = min(int(font_size * increase_factor), int(font_size * 1.1))
        return translated_text, new_font_size
    
    return translated_text, font_size


def calculate_text_rotation(polygon: list[tuple[int, int]]) -> float:
    """
    Calculate text rotation angle from polygon.
    
    Args:
        polygon: List of (x, y) coordinates
        
    Returns:
        Rotation angle in degrees (0 = horizontal)
    """
    if len(polygon) < 2:
        return 0.0
    
    # Use first two points to determine angle
    x1, y1 = polygon[0]
    x2, y2 = polygon[1] if len(polygon) > 1 else polygon[0]
    
    # Calculate angle
    dx = x2 - x1
    dy = y2 - y1
    
    if dx == 0:
        return 90.0 if dy > 0 else -90.0
    
    angle_rad = math.atan2(dy, dx)
    angle_deg = math.degrees(angle_rad)
    
    # Normalize to -45 to 45 degrees (horizontal text)
    if abs(angle_deg) > 45:
        angle_deg = angle_deg - 90 if angle_deg > 0 else angle_deg + 90
    
    return angle_deg


def detect_overlapping_regions(
    regions: list,
    overlap_threshold: float = 0.3
) -> list[list[int]]:
    """
    Detect overlapping text regions.
    
    Args:
        regions: List of TextRegion objects
        overlap_threshold: Minimum overlap ratio to consider overlapping (0.0-1.0)
        
    Returns:
        List of groups, where each group contains indices of overlapping regions
    """
    groups = []
    used = set()
    
    for i, region1 in enumerate(regions):
        if i in used:
            continue
        
        group = [i]
        x1_1, y1_1, x2_1, y2_1 = region1.bbox
        
        for j, region2 in enumerate(regions[i+1:], start=i+1):
            if j in used:
                continue
            
            x1_2, y1_2, x2_2, y2_2 = region2.bbox
            
            # Calculate intersection
            x1_int = max(x1_1, x1_2)
            y1_int = max(y1_1, y1_2)
            x2_int = min(x2_1, x2_2)
            y2_int = min(y2_1, y2_2)
            
            if x2_int > x1_int and y2_int > y1_int:
                # Calculate overlap area
                intersection_area = (x2_int - x1_int) * (y2_int - y1_int)
                area1 = (x2_1 - x1_1) * (y2_1 - y1_1)
                area2 = (x2_2 - x1_2) * (y2_2 - y1_2)
                
                # Overlap ratio relative to smaller region
                min_area = min(area1, area2)
                if min_area > 0:
                    overlap_ratio = intersection_area / min_area
                    
                    if overlap_ratio >= overlap_threshold:
                        group.append(j)
                        used.add(j)
        
        if len(group) > 1:
            groups.append(group)
            used.add(i)
    
    return groups

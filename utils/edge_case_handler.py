"""
Edge case handling for translation pipeline.
"""

from ocr.text_region import TextRegion
from utils.text_processor import detect_overlapping_regions


class EdgeCaseHandler:
    """
    Handles various edge cases in text detection and translation.
    """
    
    def __init__(self):
        """Initialize edge case handler."""
        self.last_frame_regions: dict[str, list[TextRegion]] = {}  # For motion detection
        self.frame_count = 0
    
    def filter_low_confidence(self, regions: list[TextRegion], threshold: float = 0.6) -> list[TextRegion]:
        """
        Filter out low confidence detections.
        
        Args:
            regions: List of text regions
            threshold: Minimum confidence (default: 0.6)
            
        Returns:
            Filtered list of regions
        """
        return [r for r in regions if r.confidence >= threshold]
    
    def detect_rapid_changes(
        self,
        regions: list[TextRegion],
        frame_hash: str,
        motion_threshold: float = 0.3
    ) -> list[TextRegion]:
        """
        Detect and filter rapidly changing text (e.g., video subtitles).
        
        Args:
            regions: Current frame regions
            frame_hash: Hash of current frame
            motion_threshold: Motion threshold (default: 0.3)
            
        Returns:
            Filtered regions (may skip some if high motion)
        """
        # Simple implementation: if regions changed significantly, may skip
        # In a full implementation, would track region positions over time
        
        if frame_hash in self.last_frame_regions:
            # Compare with previous frame
            prev_regions = self.last_frame_regions[frame_hash]
            
            # Calculate change ratio
            if len(prev_regions) > 0:
                # Simple heuristic: if >30% of regions are new, might be rapid change
                current_ids = {r.id for r in regions}
                prev_ids = {r.id for r in prev_regions}
                
                new_count = len(current_ids - prev_ids)
                change_ratio = new_count / len(prev_ids) if len(prev_ids) > 0 else 0
                
                if change_ratio > motion_threshold:
                    # High motion - only keep high confidence regions
                    return [r for r in regions if r.confidence >= 0.7]
        
        # Store for next frame
        self.last_frame_regions[frame_hash] = regions
        return regions
    
    def handle_overlapping_regions(
        self,
        regions: list[TextRegion]
    ) -> list[TextRegion]:
        """
        Handle overlapping text regions (e.g., dropdown over button).
        
        Args:
            regions: List of text regions
            
        Returns:
            Processed regions with z-order handling
        """
        overlapping_groups = detect_overlapping_regions(regions, overlap_threshold=0.3)
        
        if not overlapping_groups:
            return regions
        
        # For each overlapping group, keep the one with highest confidence
        # or process in z-order (simplified: use confidence)
        to_remove = set()
        
        for group in overlapping_groups:
            if len(group) > 1:
                # Sort by confidence, keep highest
                group_regions = [(i, regions[i]) for i in group]
                group_regions.sort(key=lambda x: x[1].confidence, reverse=True)
                
                # Mark lower confidence ones for removal
                for i, _ in group_regions[1:]:
                    to_remove.add(i)
        
        # Return filtered list
        return [r for i, r in enumerate(regions) if i not in to_remove]
    
    def process_regions(self, regions: list[TextRegion], frame_hash: str) -> list[TextRegion]:
        """
        Process regions through all edge case handlers.
        
        Args:
            regions: List of text regions
            frame_hash: Frame identifier for motion detection
            
        Returns:
            Processed regions
        """
        # Filter low confidence
        regions = self.filter_low_confidence(regions, threshold=0.6)
        
        # Handle overlapping
        regions = self.handle_overlapping_regions(regions)
        
        # Detect rapid changes
        regions = self.detect_rapid_changes(regions, frame_hash)
        
        return regions

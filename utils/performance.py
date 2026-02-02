"""
Performance monitoring and metrics tracking.
"""

import time
from dataclasses import dataclass, field
from collections import deque


@dataclass
class FrameMetrics:
    """Metrics for a single frame."""
    frame_number: int
    capture_time: float = 0.0
    ocr_time: float = 0.0
    translation_time: float = 0.0
    inpainting_time: float = 0.0
    rendering_time: float = 0.0
    total_time: float = 0.0
    cache_hit_rate: float = 0.0
    text_regions_count: int = 0


class PerformanceMonitor:
    """
    Tracks performance metrics across frames.
    
    Example:
        >>> monitor = PerformanceMonitor()
        >>> monitor.record_frame(metrics)
        >>> stats = monitor.get_stats()
    """
    
    def __init__(self, window_size: int = 100):
        """
        Initialize performance monitor.
        
        Args:
            window_size: Number of recent frames to track (default: 100)
        """
        self.window_size = window_size
        self.metrics_history: deque[FrameMetrics] = deque(maxlen=window_size)
        self.start_time = time.perf_counter()
        self.frame_count = 0
    
    def record_frame(self, metrics: FrameMetrics):
        """
        Record metrics for a frame.
        
        Args:
            metrics: FrameMetrics object
        """
        self.metrics_history.append(metrics)
        self.frame_count += 1
    
    def get_stats(self) -> dict:
        """
        Get aggregated statistics.
        
        Returns:
            Dictionary with performance statistics
        """
        if not self.metrics_history:
            return {
                'frames_processed': 0,
                'average_fps': 0.0,
                'average_total_time_ms': 0.0,
                'average_ocr_time_ms': 0.0,
                'average_translation_time_ms': 0.0,
                'average_inpainting_time_ms': 0.0,
                'average_rendering_time_ms': 0.0,
                'average_cache_hit_rate': 0.0,
                'average_text_regions': 0.0
            }
        
        total_frames = len(self.metrics_history)
        
        avg_total = sum(m.total_time for m in self.metrics_history) / total_frames
        avg_ocr = sum(m.ocr_time for m in self.metrics_history) / total_frames
        avg_translation = sum(m.translation_time for m in self.metrics_history) / total_frames
        avg_inpainting = sum(m.inpainting_time for m in self.metrics_history) / total_frames
        avg_rendering = sum(m.rendering_time for m in self.metrics_history) / total_frames
        avg_cache_hit = sum(m.cache_hit_rate for m in self.metrics_history) / total_frames
        avg_regions = sum(m.text_regions_count for m in self.metrics_history) / total_frames
        
        # Calculate FPS
        if avg_total > 0:
            fps = 1000.0 / avg_total
        else:
            fps = 0.0
        
        return {
            'frames_processed': self.frame_count,
            'average_fps': fps,
            'average_total_time_ms': avg_total,
            'average_ocr_time_ms': avg_ocr,
            'average_translation_time_ms': avg_translation,
            'average_inpainting_time_ms': avg_inpainting,
            'average_rendering_time_ms': avg_rendering,
            'average_cache_hit_rate': avg_cache_hit,
            'average_text_regions': avg_regions
        }
    
    def print_stats(self):
        """Print current statistics to console."""
        stats = self.get_stats()
        print("\n" + "=" * 60)
        print("Performance Statistics")
        print("=" * 60)
        print(f"Frames Processed: {stats['frames_processed']}")
        print(f"Average FPS: {stats['average_fps']:.2f}")
        print(f"Average Total Time: {stats['average_total_time_ms']:.1f}ms")
        print(f"  - OCR: {stats['average_ocr_time_ms']:.1f}ms")
        print(f"  - Translation: {stats['average_translation_time_ms']:.1f}ms")
        print(f"  - Inpainting: {stats['average_inpainting_time_ms']:.1f}ms")
        print(f"  - Rendering: {stats['average_rendering_time_ms']:.1f}ms")
        print(f"Cache Hit Rate: {stats['average_cache_hit_rate']:.1%}")
        print(f"Average Text Regions per Frame: {stats['average_text_regions']:.1f}")
        print("=" * 60)

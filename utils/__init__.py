"""Utility modules."""

from .performance import PerformanceMonitor, FrameMetrics
from .gpu_manager import clear_gpu_cache, get_gpu_memory_usage, should_switch_to_cpu
from .edge_case_handler import EdgeCaseHandler
from .error_handler import ErrorHandler, DegradationLevel, GracefulDegradation
from .profiler import PerformanceProfiler, time_operation
from .text_processor import (
    detect_mixed_content,
    restore_mixed_content,
    handle_translation_length_mismatch,
    calculate_text_rotation,
    detect_overlapping_regions
)

__all__ = [
    'PerformanceMonitor', 'FrameMetrics',
    'clear_gpu_cache', 'get_gpu_memory_usage', 'should_switch_to_cpu',
    'EdgeCaseHandler',
    'ErrorHandler', 'DegradationLevel', 'GracefulDegradation',
    'PerformanceProfiler', 'time_operation',
    'detect_mixed_content', 'restore_mixed_content',
    'handle_translation_length_mismatch', 'calculate_text_rotation',
    'detect_overlapping_regions'
]

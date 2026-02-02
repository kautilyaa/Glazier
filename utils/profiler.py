"""
Performance profiling utilities.
"""

import time
import cProfile
import pstats
import io
from contextlib import contextmanager
from typing import Generator


class PerformanceProfiler:
    """
    Performance profiler for identifying bottlenecks.
    
    Example:
        >>> profiler = PerformanceProfiler()
        >>> with profiler.profile("ocr_operation"):
        ...     result = detector.detect_text(frame)
        >>> profiler.print_stats()
    """
    
    def __init__(self):
        """Initialize profiler."""
        self.profiler = cProfile.Profile()
        self.profiles: dict[str, pstats.Stats] = {}
    
    @contextmanager
    def profile(self, operation_name: str) -> Generator[None, None, None]:
        """
        Context manager for profiling an operation.
        
        Args:
            operation_name: Name of the operation being profiled
        """
        self.profiler.enable()
        start_time = time.perf_counter()
        
        try:
            yield
        finally:
            elapsed = time.perf_counter() - start_time
            self.profiler.disable()
            
            # Create stats
            s = io.StringIO()
            ps = pstats.Stats(self.profiler, stream=s)
            ps.sort_stats('cumulative')
            ps.print_stats(20)  # Top 20 functions
            
            self.profiles[operation_name] = {
                'stats': ps,
                'elapsed': elapsed,
                'output': s.getvalue()
            }
    
    def print_stats(self, operation_name: str | None = None):
        """
        Print profiling statistics.
        
        Args:
            operation_name: Specific operation to print, or None for all
        """
        if operation_name:
            if operation_name in self.profiles:
                profile = self.profiles[operation_name]
                print(f"\n{'='*60}")
                print(f"Profile: {operation_name}")
                print(f"Elapsed Time: {profile['elapsed']*1000:.2f}ms")
                print(f"{'='*60}")
                print(profile['output'])
        else:
            for name, profile in self.profiles.items():
                print(f"\n{'='*60}")
                print(f"Profile: {name}")
                print(f"Elapsed Time: {profile['elapsed']*1000:.2f}ms")
                print(f"{'='*60}")
                print(profile['output'])
    
    def get_slowest_operations(self, top_n: int = 5) -> list[tuple[str, float]]:
        """
        Get slowest operations.
        
        Args:
            top_n: Number of slowest operations to return
            
        Returns:
            List of (operation_name, elapsed_time) tuples
        """
        sorted_ops = sorted(
            self.profiles.items(),
            key=lambda x: x[1]['elapsed'],
            reverse=True
        )
        return [(name, profile['elapsed']) for name, profile in sorted_ops[:top_n]]


@contextmanager
def time_operation(operation_name: str) -> Generator[None, None, None]:
    """
    Simple timing context manager.
    
    Example:
        >>> with time_operation("my_function"):
        ...     my_function()
    """
    start = time.perf_counter()
    try:
        yield
    finally:
        elapsed = (time.perf_counter() - start) * 1000
        print(f"{operation_name}: {elapsed:.2f}ms")

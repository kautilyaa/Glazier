"""
Thread-safe frame queue for multi-threaded pipeline.
"""

import queue
import numpy as np


class FrameQueue:
    """
    Thread-safe bounded queue for frames.
    
    Example:
        >>> frame_queue = FrameQueue(maxsize=2)
        >>> frame_queue.put(frame, frame_number)
        >>> frame, number = frame_queue.get(timeout=1.0)
    """
    
    def __init__(self, maxsize: int = 2):
        """
        Initialize frame queue.
        
        Args:
            maxsize: Maximum queue size (default: 2)
        """
        self.queue = queue.Queue(maxsize=maxsize)
        self.dropped_frames = 0
    
    def put(self, frame: np.ndarray, frame_number: int, block: bool = False, timeout: float | None = None) -> bool:
        """
        Put frame in queue.
        
        Args:
            frame: Frame to add
            frame_number: Frame number/identifier
            block: Whether to block if queue is full
            timeout: Timeout in seconds (None = no timeout)
            
        Returns:
            True if successfully added, False if dropped
        """
        try:
            self.queue.put((frame, frame_number), block=block, timeout=timeout)
            return True
        except queue.Full:
            self.dropped_frames += 1
            return False
    
    def get(self, timeout: float | None = None) -> tuple[np.ndarray, int] | None:
        """
        Get frame from queue.
        
        Args:
            timeout: Timeout in seconds (None = no timeout)
            
        Returns:
            Tuple of (frame, frame_number) or None if timeout
        """
        try:
            return self.queue.get(timeout=timeout)
        except queue.Empty:
            return None
    
    def empty(self) -> bool:
        """Check if queue is empty."""
        return self.queue.empty()
    
    def qsize(self) -> int:
        """Get current queue size."""
        return self.queue.qsize()
    
    def clear(self):
        """Clear all items from queue."""
        while not self.queue.empty():
            try:
                self.queue.get_nowait()
            except queue.Empty:
                break

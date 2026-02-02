"""
Comprehensive error handling and graceful degradation.
"""

from __future__ import annotations

import logging
from typing import Callable
import traceback
from enum import Enum


class ErrorLevel(Enum):
    """Error severity levels."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class DegradationLevel(Enum):
    """System degradation levels."""
    FULL = "full"              # All features working
    REDUCED_QUALITY = "reduced"  # Reduced quality, core features work
    MINIMAL = "minimal"        # Minimal functionality
    FALLBACK = "fallback"      # Fallback mode only


class ErrorHandler:
    """
    Centralized error handling with graceful degradation.
    
    Example:
        >>> handler = ErrorHandler()
        >>> handler.handle_error(ValueError("test"), degrade_to=DegradationLevel.REDUCED_QUALITY)
    """
    
    def __init__(self):
        """Initialize error handler."""
        self.logger = self._setup_logger()
        self.current_level = DegradationLevel.FULL
        self.error_counts: dict[str, int] = {}
        self.max_errors_per_component = 5
        
    def _setup_logger(self) -> logging.Logger:
        """Setup logging configuration."""
        logger = logging.getLogger("ScreenTranslator")
        logger.setLevel(logging.DEBUG)
        
        # Create file handler
        file_handler = logging.FileHandler("screen_translator.log")
        file_handler.setLevel(logging.DEBUG)
        
        # Create console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        # Add handlers
        if not logger.handlers:
            logger.addHandler(file_handler)
            logger.addHandler(console_handler)
        
        return logger
    
    def handle_error(
        self,
        error: Exception,
        component: str = "unknown",
        degrade_to: DegradationLevel | None = None,
        fallback: Callable[..., object] | None = None
    ) -> bool:
        """
        Handle an error with optional degradation.
        
        Args:
            error: Exception that occurred
            component: Component name where error occurred
            degrade_to: Degradation level to switch to
            fallback: Fallback function to call
            
        Returns:
            True if error was handled, False if critical
        """
        error_type = type(error).__name__
        error_key = f"{component}:{error_type}"
        
        # Track error count
        self.error_counts[error_key] = self.error_counts.get(error_key, 0) + 1
        
        # Log error
        self.logger.error(
            f"Error in {component}: {error_type}: {str(error)}",
            exc_info=True
        )
        
        # Check if too many errors
        if self.error_counts[error_key] >= self.max_errors_per_component:
            self.logger.critical(
                f"Too many errors in {component}, switching to degraded mode"
            )
            if degrade_to:
                self.current_level = degrade_to
        
        # Try fallback if provided
        if fallback:
            try:
                result = fallback()
                self.logger.info(f"Fallback succeeded for {component}")
                return True
            except Exception as fallback_error:
                self.logger.error(
                    f"Fallback also failed for {component}: {fallback_error}"
                )
        
        # Determine if error is recoverable
        if degrade_to and degrade_to != DegradationLevel.FALLBACK:
            return True
        
        return False
    
    def should_degrade(self) -> bool:
        """Check if system should degrade."""
        return self.current_level != DegradationLevel.FULL
    
    def get_degradation_level(self) -> DegradationLevel:
        """Get current degradation level."""
        return self.current_level
    
    def reset_error_counts(self):
        """Reset error counts (call after successful recovery)."""
        self.error_counts.clear()
        self.current_level = DegradationLevel.FULL


class GracefulDegradation:
    """
    Manages graceful degradation levels.
    """
    
    @staticmethod
    def handle_ocr_failure(detector, frame) -> list:
        """Handle OCR failure - retry with 2x resolution."""
        try:
            import cv2
            # Upscale frame
            h, w = frame.shape[:2]
            upscaled = cv2.resize(frame, (w * 2, h * 2), interpolation=cv2.INTER_CUBIC)
            return detector.detect_text(upscaled)
        except:
            return []
    
    @staticmethod
    def handle_translation_timeout(translator, text, source_lang) -> str:
        """Handle translation timeout - return original text."""
        return text
    
    @staticmethod
    def handle_gpu_oom() -> bool:
        """Handle GPU out of memory - switch to CPU."""
        try:
            import torch
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            return True
        except:
            return False
    
    @staticmethod
    def handle_inpainting_crash(frame, regions) -> tuple:
        """Handle inpainting crash - skip inpainting, use highlight mode."""
        # Return original frame with regions marked
        return frame, regions

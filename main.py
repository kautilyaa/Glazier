"""
Main entry point for the real-time screen translation application.

Phase 6: Polish & Testing
- Comprehensive error handling
- Graceful degradation
- Performance profiling
- Production-ready quality
"""

import os
import warnings

# Disable PaddleX model-source connectivity check to avoid CFData assertion crash
# on macOS (see __CFDataValidateRange in Core Foundation).
os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")

# Suppress PyTorch MPS pin_memory warning on Apple Silicon (not supported there).
warnings.filterwarnings(
    "ignore",
    message=".*pin_memory.*not supported on MPS.*",
    category=UserWarning,
    module="torch.utils.data.dataloader",
)

import time
import sys
import threading
import gc
import cv2
import numpy as np
from capture.screen_capture import ScreenCapture
from capture.frame_queue import FrameQueue
from ocr.text_detector import TextDetector
from translation.translator import Translator
from inpainting.ai_inpainter import AdaptiveInpainter
from rendering.text_renderer import TextRenderer
from rendering.enhanced_renderer import EnhancedTextRenderer
from utils.performance import PerformanceMonitor, FrameMetrics
from utils.gpu_manager import clear_gpu_cache, get_gpu_memory_usage, should_switch_to_cpu
from utils.edge_case_handler import EdgeCaseHandler
from utils.config import ConfigManager, AppConfig
from utils.error_handler import ErrorHandler, DegradationLevel, GracefulDegradation
from ui.system_tray import SystemTray
from ui.hotkeys import HotkeyManager
from ui.settings_panel import SettingsPanel

# Platform detection: OpenCV GUI on macOS must run on the main thread (Cocoa/AppKit).
IS_MACOS = sys.platform == "darwin"
IS_WINDOWS = sys.platform == "win32"
IS_LINUX = sys.platform.startswith("linux")
DISPLAY_ON_MAIN_THREAD = IS_MACOS

# Target languages for hidden dropdown (name, code). Press 'l' to show, 1-9/0 to select.
TARGET_LANGUAGES = [
    ("English", "en"),
    ("Hindi", "hi"),
    ("Bengali", "bn"),
    ("Tamil", "ta"),
    ("Telugu", "te"),
    ("Spanish", "es"),
    ("French", "fr"),
    ("German", "de"),
    ("Italian", "it"),
    ("Portuguese", "pt"),
    ("Russian", "ru"),
    ("Japanese", "ja"),
    ("Chinese", "zh"),
    ("Korean", "ko"),
    ("Arabic", "ar"),

]


class ScreenTranslator:
    """
    Main application class with multi-threaded pipeline and Phase 3 optimizations.
    
    Architecture:
    [Capture Thread] → [Frame Queue] → [Processing Thread] → [Result Queue] → [Display Thread]
    """
    
    def __init__(self, config: AppConfig | None = None):
        """
        Initialize screen translator.
        
        Args:
            config: Application configuration (default: None, loads from file)
        """
        # Load configuration
        config_mgr = ConfigManager()
        self.config = config if config else config_mgr.load()
        self.config_mgr = config_mgr
        
        self.target_lang = self.config.target_language
        self.capture_interval = self.config.capture_interval
        self.running = False
        self.paused = False
        self.cache_file = self.config.cache_file
        
        # UI components
        self.tray = SystemTray()
        self.hotkeys = HotkeyManager()
        self.settings_panel = None
        
        # Initialize components
        print("Initializing components...")
        self.capture = ScreenCapture(capture_mode=self.config.capture_mode)
        
        # Initialize OCR with GPU
        print("Initializing OCR...")
        self.detector = TextDetector(
            use_gpu=True,
            lang=self.config.source_language if self.config.source_language != "auto" else 'en',
            confidence_threshold=self.config.confidence_threshold
        )
        
        # Initialize translator with cache persistence
        print("Initializing translator with cache...")
        self.translator = Translator(target_lang=self.target_lang, cache_size=10000, cache_file=self.cache_file)
        # Load cache from disk if exists
        self.translator.cache.load_from_disk()
        
        # Initialize adaptive inpainter (with LaMa AI support)
        print("Initializing inpainter...")
        self.inpainter = AdaptiveInpainter(use_ai=True)
        
        # Use enhanced renderer for better quality
        self.renderer = EnhancedTextRenderer()
        self.monitor = PerformanceMonitor()
        self.edge_case_handler = EdgeCaseHandler()
        self.error_handler = ErrorHandler()
        
        # Thread-safe queues
        self.frame_queue = FrameQueue(maxsize=2)
        self.result_queue = FrameQueue(maxsize=2)
        
        # Threads
        self.capture_thread = None
        self.process_thread = None
        self.display_thread = None
        
        # Frame tracking
        self.frame_number = 0
        self.last_frame_hash = None
        
        # Hidden language dropdown (press 'l' in display window to show)
        self._language_overlay_visible = False
        
        # Memory management
        self._last_gpu_check = 0
        self._gpu_check_interval = 100  # Check every 100 frames
        self._last_cleanup = 0
        self._cleanup_interval = 50  # Cleanup every 50 frames
        
        # Visual feedback
        self.show_fps = False
        self.show_confidence = True
        
        # Setup UI
        self._setup_ui()
        
        print("Initialization complete.")
    
    def _setup_ui(self):
        """Setup UI components (tray, hotkeys)."""
        # Setup system tray
        self.tray.set_callbacks(
            on_start=self.start,
            on_stop=self.stop,
            on_pause=self.pause,
            on_resume=self.resume,
            on_settings=self.show_settings,
            on_exit=self.quit
        )
        self.tray.start()
        
        # Setup hotkeys
        self.hotkeys.register_defaults(
            on_toggle=self._toggle_translation,
            on_pause=self._toggle_pause,
            on_cycle_language=self._cycle_language,
            on_transparency_up=self._increase_transparency,
            on_transparency_down=self._decrease_transparency
        )
        self.hotkeys.start()
    
    def _toggle_translation(self):
        """Toggle translation on/off."""
        if self.running:
            self.stop()
        else:
            self.start()
    
    def _toggle_pause(self):
        """Toggle pause/resume."""
        if self.paused:
            self.resume()
        else:
            self.pause()
    
    def _set_target_language(self, lang_code: str):
        """Set target language and persist config."""
        self.target_lang = lang_code
        self.translator.set_target_language(self.target_lang)
        self.config.target_language = self.target_lang
        self.config_mgr.save(self.config)
        print(f"Target language changed to: {self.target_lang}")
    
    def _cycle_language(self):
        """Cycle through target languages."""
        codes = [code for _, code in TARGET_LANGUAGES]
        try:
            current_idx = codes.index(self.target_lang)
            next_idx = (current_idx + 1) % len(codes)
        except ValueError:
            next_idx = 0
        self._set_target_language(codes[next_idx])
    
    def _increase_transparency(self):
        """Increase overlay transparency."""
        self.config.overlay_transparency = min(1.0, self.config.overlay_transparency + 0.1)
        self.config_mgr.save(self.config)
        print(f"Transparency: {int(self.config.overlay_transparency * 100)}%")
    
    def _decrease_transparency(self):
        """Decrease overlay transparency."""
        self.config.overlay_transparency = max(0.0, self.config.overlay_transparency - 0.1)
        self.config_mgr.save(self.config)
        print(f"Transparency: {int(self.config.overlay_transparency * 100)}%")
    
    def show_settings(self):
        """Show settings panel."""
        if self.settings_panel:
            return
        
        self.settings_panel = SettingsPanel(self.config)
        self.settings_panel.set_on_save(self._on_settings_saved)
        self.settings_panel.show()
        self.settings_panel = None
    
    def _on_settings_saved(self, config: AppConfig):
        """Handle settings save."""
        self.config = config
        self.config_mgr.save(config)
        
        # Update runtime settings
        self.target_lang = config.target_language
        self.capture_interval = config.capture_interval
        self.capture.capture_mode = getattr(config, "capture_mode", "focused_window")
        self.translator.set_target_language(config.target_language)
        self.detector.set_confidence_threshold(config.confidence_threshold)
        
        print("Settings saved and applied.")
    
    def pause(self):
        """Pause translation."""
        self.paused = True
        self.tray.set_paused(True)
        print("Translation paused")
    
    def resume(self):
        """Resume translation."""
        self.paused = False
        self.tray.set_paused(False)
        print("Translation resumed")
    
    def quit(self):
        """Quit application."""
        self.stop()
        sys.exit(0)
    
    def _capture_loop(self):
        """Capture thread: continuously captures frames."""
        print("Capture thread started")
        
        while self.running:
            if self.paused:
                time.sleep(0.1)
                continue
            
            try:
                result = self.capture.capture_with_timing(min_interval=self.capture_interval)
                
                if result is not None:
                    frame, _ = result
                    self.frame_number += 1
                    
                    # Check for duplicate frames (simple hash-based)
                    frame_hash = hash(frame.tobytes())
                    if frame_hash == self.last_frame_hash:
                        continue  # Skip duplicate
                    self.last_frame_hash = frame_hash
                    
                    # Put frame in queue (non-blocking, drop if full)
                    self.frame_queue.put(frame, self.frame_number, block=False)
                else:
                    time.sleep(0.1)
                    
            except Exception as e:
                print(f"Error in capture loop: {e}")
                time.sleep(0.1)
        
        print("Capture thread stopped")
    
    def _process_loop(self):
        """Processing thread: OCR, translation, inpainting, rendering."""
        print("Processing thread started")
        
        while self.running:
            if self.paused:
                time.sleep(0.1)
                continue
            
            # Get frame from queue
            result = self.frame_queue.get(timeout=0.1)
            if result is None:
                continue
            
            frame, frame_num = result
            metrics = FrameMetrics(frame_number=frame_num)
            total_start = time.perf_counter()
            
            try:
                # GPU memory management
                if frame_num % self._gpu_check_interval == 0:
                    if should_switch_to_cpu():
                        print("Warning: GPU memory high, clearing cache...")
                        try:
                            clear_gpu_cache()
                            gc.collect()
                        except Exception as e:
                            self.error_handler.handle_error(
                                e, component="GPU_Memory",
                                degrade_to=DegradationLevel.REDUCED_QUALITY,
                                fallback=GracefulDegradation.handle_gpu_oom
                            )
                
                # Periodic cleanup
                if frame_num % self._cleanup_interval == 0:
                    gc.collect()
                    # Cleanup old cache entries
                    if hasattr(self.translator.cache, 'cleanup_old_entries'):
                        self.translator.cache.cleanup_old_entries(max_age_hours=24)
                
                # Step 1: OCR - Text Detection
                ocr_start = time.perf_counter()
                try:
                    text_regions = self.detector.detect_text(frame)
                except Exception as e:
                    # OCR failure - try graceful degradation
                    if not self.error_handler.handle_error(
                        e, component="OCR",
                        degrade_to=DegradationLevel.REDUCED_QUALITY,
                        fallback=lambda: GracefulDegradation.handle_ocr_failure(self.detector, frame)
                    ):
                        continue
                    text_regions = []
                
                metrics.ocr_time = (time.perf_counter() - ocr_start) * 1000
                
                # Handle edge cases
                frame_hash = str(hash(frame.tobytes()))
                text_regions = self.edge_case_handler.process_regions(text_regions, frame_hash)
                metrics.text_regions_count = len(text_regions)
                
                if not text_regions:
                    # No text detected, skip processing
                    continue
                
                # Step 2: Translation
                translation_start = time.perf_counter()
                translations = {}
                
                for region in text_regions:
                    try:
                        translated = self.translator.translate(
                            region.original_text,
                            source_lang=region.detected_language
                        )
                        translations[region.id] = translated
                    except Exception as e:
                        # Translation failure - use original text
                        self.error_handler.handle_error(
                            e, component="Translation",
                            degrade_to=DegradationLevel.REDUCED_QUALITY,
                            fallback=lambda: GracefulDegradation.handle_translation_timeout(
                                self.translator, region.original_text, region.detected_language
                            )
                        )
                        translations[region.id] = region.original_text
                
                metrics.translation_time = (time.perf_counter() - translation_start) * 1000
                
                # Get cache stats
                cache_stats = self.translator.get_cache_stats()
                metrics.cache_hit_rate = cache_stats.get('hit_rate', 0.0)
                
                # Step 3: Inpainting (using adaptive inpainter)
                inpainting_start = time.perf_counter()
                # Convert frame to RGB for inpainting
                frame_rgb = frame.copy()
                if len(frame_rgb.shape) == 3 and frame_rgb.shape[2] == 4:
                    frame_rgb = frame_rgb[:, :, :3]  # Remove alpha
                if len(frame_rgb.shape) == 3:
                    frame_rgb = cv2.cvtColor(frame_rgb, cv2.COLOR_BGRA2RGB)
                
                try:
                    inpainted_frame = self.inpainter.inpaint_regions(frame_rgb, text_regions)
                except Exception as e:
                    # Inpainting failure - skip inpainting, use highlight mode
                    self.error_handler.handle_error(
                        e, component="Inpainting",
                        degrade_to=DegradationLevel.MINIMAL,
                        fallback=lambda: GracefulDegradation.handle_inpainting_crash(frame_rgb, text_regions)
                    )
                    inpainted_frame = frame_rgb  # Use original frame
                
                metrics.inpainting_time = (time.perf_counter() - inpainting_start) * 1000
                
                # Step 4: Text Rendering (timing always recorded)
                rendering_start = time.perf_counter()
                try:
                    final_frame = self.renderer.render_text(inpainted_frame, text_regions, translations)
                    final_frame = cv2.cvtColor(final_frame, cv2.COLOR_RGB2BGR)
                except (OSError, ZeroDivisionError) as e:
                    # PIL division-by-zero or font error - use inpainted frame without text
                    final_frame = cv2.cvtColor(inpainted_frame, cv2.COLOR_RGB2BGR)
                finally:
                    metrics.rendering_time = (time.perf_counter() - rendering_start) * 1000
                
                metrics.total_time = (time.perf_counter() - total_start) * 1000
                
                # Record metrics
                self.monitor.record_frame(metrics)
                
                # Put result in queue
                self.result_queue.put(final_frame, frame_num, block=False)
                
                # Print progress (less verbose)
                if frame_num % 10 == 0:  # Print every 10 frames
                    gpu_mem = get_gpu_memory_usage()
                    gpu_str = f" | GPU: {gpu_mem:.0f}MB" if gpu_mem else ""
                    print(f"Frame {frame_num}: "
                          f"{len(text_regions)} regions | "
                          f"Total: {metrics.total_time:.0f}ms | "
                          f"Cache: {metrics.cache_hit_rate:.0%}{gpu_str}")
                
            except Exception as e:
                print(f"Error processing frame {frame_num}: {e}")
                import traceback
                traceback.print_exc()
                continue
        
        print("Processing thread stopped")
    
    def _display_loop(self):
        """Display thread: shows processed frames with visual feedback."""
        print("Display thread started")
        window_name = "Screen Translation - Phase 6"
        cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
        cv2.setWindowProperty(window_name, cv2.WND_PROP_TOPMOST, 1)
        
        # Set window transparency if supported
        try:
            cv2.setWindowProperty(window_name, cv2.WND_PROP_TOPMOST, 1)
        except:
            pass
        
        last_stats_print = time.perf_counter()
        fps_history = []
        
        while self.running:
            # Get result from queue
            result = self.result_queue.get(timeout=0.1)
            if result is not None:
                frame, frame_num = result
                
                # Add visual feedback overlay
                frame_with_overlay = self._add_visual_feedback(frame, frame_num, fps_history)
                cv2.imshow(window_name, frame_with_overlay)
            
            # Check for quit and hotkeys
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                self.running = False
                break
            elif key == ord('l'):
                # Toggle hidden language dropdown
                self._language_overlay_visible = not self._language_overlay_visible
            elif self._language_overlay_visible:
                if key == 27:  # Esc
                    self._language_overlay_visible = False
                elif ord('1') <= key <= ord('9'):
                    idx = key - ord('1')
                    if idx < len(TARGET_LANGUAGES):
                        _, code = TARGET_LANGUAGES[idx]
                        self._set_target_language(code)
                        self._language_overlay_visible = False
                elif key == ord('0') and len(TARGET_LANGUAGES) >= 10:
                    _, code = TARGET_LANGUAGES[9]
                    self._set_target_language(code)
                    self._language_overlay_visible = False
                elif ord('a') <= key <= ord('e'):
                    idx = 10 + (key - ord('a'))
                    if idx < len(TARGET_LANGUAGES):
                        _, code = TARGET_LANGUAGES[idx]
                        self._set_target_language(code)
                        self._language_overlay_visible = False
            elif key == ord('f'):
                # Toggle FPS display
                self.show_fps = not self.show_fps
            elif key == ord('c'):
                # Toggle confidence indicators
                self.show_confidence = not self.show_confidence
            
            # Print stats every 5 seconds
            current_time = time.perf_counter()
            if current_time - last_stats_print > 5.0:
                self.monitor.print_stats()
                last_stats_print = current_time
        
        cv2.destroyAllWindows()
        print("Display thread stopped")
    
    def _add_visual_feedback(self, frame: np.ndarray, frame_num: int, fps_history: list) -> np.ndarray:
        """Add visual feedback overlay to frame."""
        overlay = frame.copy()
        h, w = overlay.shape[:2]
        
        # Calculate FPS
        current_time = time.perf_counter()
        fps_history.append(current_time)
        if len(fps_history) > 10:
            fps_history.pop(0)
        
        if len(fps_history) > 1:
            delta = fps_history[-1] - fps_history[0]
            fps = len(fps_history) / delta if delta > 0 else 0.0
        else:
            fps = 0.0
        
        # Draw FPS counter
        if self.show_fps:
            fps_text = f"FPS: {fps:.1f}"
            cv2.putText(overlay, fps_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        # Draw status indicators
        status_y = h - 20
        if self.paused:
            cv2.putText(overlay, "PAUSED", (10, status_y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        else:
            cv2.putText(overlay, "RUNNING", (10, status_y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        
        # Draw language info
        lang_text = f"Lang: {self.target_lang.upper()}"
        cv2.putText(overlay, lang_text, (w - 150, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        # Hidden language dropdown overlay (press 'l' to show)
        if self._language_overlay_visible:
            overlay = self._draw_language_dropdown(overlay, h, w)
        
        # Draw help text
        help_text = "Press 'f' FPS, 'c' confidence, 'l' language, 'q' quit"
        cv2.putText(overlay, help_text, (10, h - 50), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)
        
        return overlay
    
    def _draw_language_dropdown(self, frame: np.ndarray, h: int, w: int) -> np.ndarray:
        """Draw the hidden language dropdown panel over the frame."""
        panel_w = 280
        panel_h = min(450, 40 + len(TARGET_LANGUAGES) * 26)
        x0 = w - panel_w - 20
        y0 = 50
        # Semi-transparent dark panel
        overlay = frame.copy()
        cv2.rectangle(overlay, (x0, y0), (x0 + panel_w, y0 + panel_h), (40, 40, 40), -1)
        cv2.addWeighted(overlay, 0.85, frame, 0.15, 0, overlay)
        result = frame.copy()
        result[y0 : y0 + panel_h, x0 : x0 + panel_w] = overlay[y0 : y0 + panel_h, x0 : x0 + panel_w]
        cv2.rectangle(result, (x0, y0), (x0 + panel_w, y0 + panel_h), (200, 200, 200), 1)
        # Title
        cv2.putText(result, "Target language (1-9, 0, a-e)", (x0 + 10, y0 + 28), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        cv2.putText(result, "Esc to close", (x0 + 10, y0 + 52), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (180, 180, 180), 1)
        # Language list
        for i, (name, code) in enumerate(TARGET_LANGUAGES):
            key_label = str((i + 1) % 10) if i < 10 else chr(ord('a') + i - 10)  # 1-9, 0, a-e
            y = y0 + 78 + i * 26
            color = (0, 255, 150) if code == self.target_lang else (255, 255, 255)
            cv2.putText(result, f"  {key_label}. {name}", (x0 + 10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
        return result
    
    def start(self):
        """Start all threads."""
        if self.running:
            return
        
        self.running = True
        self.paused = False
        
        # Update tray icon
        self.tray.set_active(True)
        
        # Start threads. On macOS, OpenCV GUI (namedWindow/imshow/waitKey) must run on main thread.
        self.capture_thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.process_thread = threading.Thread(target=self._process_loop, daemon=True)
        if DISPLAY_ON_MAIN_THREAD:
            self.display_thread = None  # main thread will run display loop
        else:
            self.display_thread = threading.Thread(target=self._display_loop, daemon=True)
        
        self.capture_thread.start()
        self.process_thread.start()
        if self.display_thread:
            self.display_thread.start()
        
        print("\n" + "=" * 60)
        print("Screen Translation Started - Phase 6")
        print("=" * 60)
        print(f"Target Language: {self.target_lang}")
        print(f"Capture Interval: {self.capture_interval}s")
        print(f"Cache File: {self.cache_file}")
        print(f"OCR Engine: {self.detector.get_ocr_engine() or 'Unknown'}")
        print("\nHotkeys:")
        print("  Ctrl+Shift+T: Toggle translation")
        print("  Ctrl+Shift+P: Pause/Resume")
        print("  Ctrl+Shift+L: Cycle language")
        print("  Ctrl+Shift+Up/Down: Adjust transparency")
        print("\nDisplay Controls:")
        print("  'f': Toggle FPS display")
        print("  'c': Toggle confidence indicators")
        print("  'l': Show hidden language dropdown (1-9, 0, a-e to select)")
        print("  'q': Quit")
        print("=" * 60 + "\n")
    
    def run_display_loop(self):
        """Run display loop on current thread (use on macOS from main thread)."""
        self._display_loop()
    
    def stop(self):
        """Stop all threads and cleanup."""
        self.running = False
        
        # Update tray icon
        self.tray.set_active(False)
        
        # Wait for threads to finish
        if self.capture_thread:
            self.capture_thread.join(timeout=2.0)
        if self.process_thread:
            self.process_thread.join(timeout=2.0)
        if self.display_thread:
            self.display_thread.join(timeout=2.0)
        
        # Save cache to disk
        if hasattr(self.translator.cache, 'save_to_disk'):
            print("Saving translation cache to disk...")
            self.translator.cache.save_to_disk()
        
        # Save config
        self.config_mgr.save(self.config)
        
        # Cleanup
        clear_gpu_cache()
        gc.collect()
        self.capture.close()
        self.monitor.print_stats()
        print("\nApplication stopped.")


def main():
    """Main entry point."""
    print("=" * 60)
    print("Real-Time Screen Translation Application - Phase 6")
    print("=" * 60)
    
    try:
        # Load configuration
        config_mgr = ConfigManager()
        config = config_mgr.load()
        
        app = ScreenTranslator(config=config)
        
        # Start translation automatically
        app.start()
        
        # Run display on main thread when required (e.g. macOS); otherwise keep main thread alive.
        try:
            if DISPLAY_ON_MAIN_THREAD:
                app.run_display_loop()
            else:
                while app.running:
                    time.sleep(0.1)
        except KeyboardInterrupt:
            print("\nInterrupted by user")
        
        app.stop()
        
    except Exception as e:
        print(f"Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

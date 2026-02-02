"""
Phase 1 entry point (backup/alternative).

This is the simpler Phase 1 version that just shows bounding boxes.
Use main.py for the full Phase 2 pipeline.
"""

import time
import sys
import cv2
from capture.screen_capture import ScreenCapture
from ocr.text_detector import TextDetector
from display.bounding_box_display import draw_bounding_boxes


def main():
    """Main application loop for Phase 1 proof of concept."""
    print("Starting Screen Translation Application - Phase 1")
    print("=" * 60)
    
    # Initialize screen capture
    capture = ScreenCapture()
    monitor_info = capture.get_monitor_info()
    print(f"Monitor: {monitor_info['width']}x{monitor_info['height']}")
    print(f"Capture interval: 0.5 seconds")
    
    # Initialize OCR (this takes 2-3 seconds)
    print("Initializing OCR...")
    try:
        detector = TextDetector(use_gpu=True, lang='en', confidence_threshold=0.6)
        if not detector.is_initialized():
            print("ERROR: OCR failed to initialize. Exiting.")
            sys.exit(1)
    except Exception as e:
        print(f"ERROR: Failed to initialize OCR: {e}")
        print("Please ensure PaddleOCR is installed: pip install paddleocr")
        sys.exit(1)
    
    print("OCR initialized successfully")
    print("Press 'q' in the display window or Ctrl+C to stop")
    print("=" * 60)
    
    frame_count = 0
    window_name = "Screen Translation - Phase 1"
    
    try:
        while True:
            # Capture frame with 0.5s minimum interval
            frame_start = time.perf_counter()
            result = capture.capture_with_timing(min_interval=0.5)
            
            if result is not None:
                frame, interval = result
                frame_count += 1
                
                # Run OCR detection
                ocr_start = time.perf_counter()
                text_regions = detector.detect_text(frame)
                ocr_time = (time.perf_counter() - ocr_start) * 1000  # Convert to ms
                
                # Draw bounding boxes
                display_start = time.perf_counter()
                annotated_frame = draw_bounding_boxes(frame, text_regions)
                display_time = (time.perf_counter() - display_start) * 1000
                
                # Display frame
                cv2.imshow(window_name, annotated_frame)
                
                total_time = (time.perf_counter() - frame_start) * 1000
                
                # Print statistics
                print(f"Frame {frame_count}: "
                      f"{len(text_regions)} text regions detected | "
                      f"OCR: {ocr_time:.1f}ms | "
                      f"Display: {display_time:.1f}ms | "
                      f"Total: {total_time:.1f}ms")
                
                # Check for 'q' key press to quit
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
            else:
                print("Failed to capture frame")
                time.sleep(0.1)  # Brief pause on error
                
    except KeyboardInterrupt:
        print("\n" + "=" * 60)
        print(f"Stopped. Total frames processed: {frame_count}")
    except Exception as e:
        print(f"Error in main loop: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        cv2.destroyAllWindows()
        capture.close()
        print("Screen capture closed.")


if __name__ == "__main__":
    main()

# Changelog

All notable changes to the Screen Translator application.

## [Unreleased] - Post-Phase 6

### Added
- **Capture mode:** Focused window (default) or full screen – translate only the selected/foreground window or the whole screen (Settings → Capture)
- **Focused-window capture:** Platform support via `capture/active_window.py` (Windows: ctypes; macOS: osascript; Linux: xdotool)
- **Hidden language dropdown:** Press `l` in the display window to show target language panel; select with 1–9, 0, a–e; Esc to close
- **Target languages:** Added Hindi, Bengali, Tamil, Telugu (15 target languages total)
- **OCR source languages:** Hindi, Bengali, Tamil, Telugu supported for OCR (set Source Language in Settings); mixed English+Indic when source is Indic
- **macOS env vars:** `GLAZIER_MACOS_TRAY=1`, `GLAZIER_MACOS_HOTKEYS=1`, `GLAZIER_MACOS_USE_PADDLE=1` to optionally enable tray, hotkeys, PaddleOCR

### Changed
- **macOS defaults:** System tray and global hotkeys disabled by default to avoid CFData crash; OCR uses EasyOCR only by default (PaddleOCR opt-in)
- **macOS conditional imports:** On macOS, `pystray`/`PIL` (system tray) and `keyboard` (hotkeys) are not imported unless env vars enable them; avoids Core Foundation `__CFDataValidateRange` assertion
- **Display on macOS:** OpenCV GUI runs on main thread (required by Cocoa/AppKit); `IS_MACOS`/`DISPLAY_ON_MAIN_THREAD` in `main.py` for platform logic
- **PaddleOCR on macOS:** Skipped by default; set `GLAZIER_MACOS_USE_PADDLE=1` to try PaddleOCR
- **Config:** Added `capture_mode` (default `"focused_window"`); old configs get default on load

### Fixed
- **Division by zero:** Guards in renderer (font size, bbox, FPS); `_safe_getbbox` and `_safe_draw_text` in `rendering/enhanced_renderer.py`; fallbacks when font metrics fail; `handle_translation_length_mismatch` guard when `original_len` is 0; rendering timing always recorded in `try`/`finally`
- **Type hints:** `callable | None` → `Callable[..., object] | None` with `from __future__ import annotations` and `typing.Callable` in `utils/error_handler.py`, `ui/system_tray.py`, `ui/hotkeys.py`, `ui/settings_panel.py` (Python 3.10 and older compatibility)
- **PyTorch MPS warning:** Suppress pin_memory warning on Apple Silicon in `main.py`

### Documentation
- **README:** macOS section, OCR engine section, capture mode, hidden dropdown, supported languages, env vars table, troubleshooting (macOS, focused window)
- **USER_GUIDE.md:** Capture mode (focused window), hidden language dropdown, full controls, supported languages (15), source language (OCR), OCR engine (Paddle vs EasyOCR), Platform notes (macOS/Linux), troubleshooting (macOS, focused window)
- **CHANGELOG:** This section

## [1.0.0] - Phase 6 Complete

### Added - Phase 6: Polish & Testing
- Comprehensive error handling with graceful degradation
- Error logging to file (`screen_translator.log`)
- Unit tests for OCR, translation, inpainting, and text processing
- Integration tests for full pipeline
- Performance profiling utilities
- User guide documentation
- Setup script for packaging
- Production-ready error recovery

### Added - Phase 5: UI/UX
- System tray icon with menu
- Global hotkeys (Ctrl+Shift+T, P, L, Up/Down)
- Settings panel with full configuration
- Visual feedback overlay (FPS, status, language)
- Configuration persistence

### Added - Phase 4: Quality Enhancement
- WCAG-compliant contrast calculation
- Rotation support for angled text
- Translation length mismatch handling
- Mixed content preservation
- Overlapping text detection
- Rapid change filtering

### Added - Phase 3: Optimization
- Cache persistence to disk
- LaMa AI inpainting integration
- GPU memory management
- Performance optimizations

### Added - Phase 2: Core Pipeline
- Multi-threaded architecture
- Real translation with Google Translate API
- Translation cache with LRU eviction
- Basic OpenCV inpainting
- Text rendering with PIL

### Added - Phase 1: Proof of Concept
- Basic screen capture
- OCR text detection
- Bounding box display

## Technical Details

### Python 3.12 Migration
- Updated all type hints to use built-in generics
- Replaced `Optional[X]` with `X | None`
- Modern Python 3.12 syntax throughout

### Performance
- Target: 2+ FPS sustained
- Cache hit rate: >80% after warmup
- Memory: Stable over long runs

### Quality
- OCR accuracy: >95% on clear text
- Translation quality: Google Translate API
- Inpainting: No visible artifacts
- Text rendering: Readable and properly positioned

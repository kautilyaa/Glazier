# Screen Translator - User Guide

## Overview

Screen Translator is a real-time application that captures your screen, detects text using OCR, translates it to your target language, and displays the translation as a seamless overlay.

## Installation

### Prerequisites

- **Python 3.12+** (Required)
- 8GB RAM minimum
- GPU recommended (GTX 1060 or equivalent) for optimal performance
- Internet connection (for translation API)

### Step-by-Step Installation

1. **Clone or download the project:**
   ```bash
   cd Glazier
   ```

2. **Create a virtual environment:**
   ```bash
   python3.12 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

   **Note:** First-time installation may take several minutes as it downloads OCR models and dependencies.

4. **Verify installation:**
   ```bash
   python main.py --help
   ```

## Quick Start

### Basic Usage

1. **Start the application:**
   ```bash
   python main.py
   ```

2. **The application will:**
   - Initialize OCR models (takes 2-3 seconds on first run)
   - Show a system tray icon
   - Open a display window showing your screen with translations

3. **To stop:**
   - Press `q` in the display window, OR
   - Right-click the system tray icon and select "Exit", OR
   - Press `Ctrl+Shift+T` to toggle off

### First Run

On first run, the application will:
- Download OCR models (one-time, ~500MB)
- Create configuration file (`app_config.json`)
- Create translation cache file (`translation_cache.json`)

## Configuration

### Settings Panel

Access settings via:
- System tray icon → Settings
- Or edit `app_config.json` directly

### Available Settings

- **Source Language:** Language of text on screen (Auto-detect, or set to Hindi/Bengali/Tamil/Telugu etc. for OCR in that script)
- **Target Language:** Language to translate to (15 languages supported; see Supported Languages below)
- **Capture:** **Focused window** (default) – capture only the selected/foreground window; or **Full screen** – capture the whole screen
- **Capture Interval:** Time between screen captures (0.1s - 2.0s)
- **Confidence Threshold:** Minimum OCR confidence (0.3 - 1.0)
- **Quality Mode:** Speed / Balanced / Quality
- **Overlay Transparency:** Transparency of overlay (0% - 100%)

### Configuration File

Settings are saved in `app_config.json`:
```json
{
  "target_language": "es",
  "source_language": "auto",
  "capture_mode": "focused_window",
  "capture_interval": 0.5,
  "confidence_threshold": 0.6,
  "overlay_transparency": 0.8,
  "quality_mode": "balanced"
}
```

- **capture_mode:** `"focused_window"` (translate only the active window) or `"full_screen"` (translate the whole screen).

## Controls

### Display Window (focus the translation window first)

- **q:** Quit application
- **f:** Toggle FPS counter display
- **c:** Toggle confidence indicators
- **l:** **Hidden language dropdown** – show target language list in a panel (top-right); press a number or letter to select, Esc to close

**Hidden language dropdown (after pressing `l`):**
- **1–9:** Select target language 1–9 (English through Chinese)
- **0:** Select language 10 (Arabic)
- **a–e:** Select languages 11–15 (Hindi, Bengali, Tamil, Telugu, etc.)
- **Esc:** Close panel without changing language
- The current language is highlighted in green.

### Global Hotkeys (when enabled)

On Windows and Linux these work from anywhere. On macOS they are **disabled by default**; set `GLAZIER_MACOS_HOTKEYS=1` to enable (see Platform Notes).

- **Ctrl+Shift+T:** Toggle translation on/off
- **Ctrl+Shift+P:** Pause/Resume translation
- **Ctrl+Shift+L:** Cycle through target languages
- **Ctrl+Shift+Up:** Increase overlay transparency
- **Ctrl+Shift+Down:** Decrease overlay transparency

### System Tray (when enabled)

On macOS the system tray is **disabled by default**; set `GLAZIER_MACOS_TRAY=1` to enable (see Platform Notes).

Right-click the system tray icon for:
- Start/Stop Translation
- Pause/Resume
- Settings
- Exit

## Features

### Capture Mode: Focused Window or Full Screen

- **Focused window (default):** Only the **currently selected/foreground window** is captured and translated. Switch to another window to translate that one.
- **Full screen:** The whole screen (primary monitor) is captured, as in earlier versions.

Set **Capture** in Settings to **Focused window** or **Full screen**. On macOS, focused-window capture may require **Accessibility** permission for your terminal or app (System Settings → Privacy & Security → Accessibility). On Linux, install **xdotool** (e.g. `sudo apt install xdotool`) for focused-window capture.

### Real-Time Translation

- Captures screen (or focused window) every 0.5 seconds (configurable)
- Detects text using AI-powered OCR
- Translates using Google Translate API
- Removes original text with inpainting
- Displays translation in same position

### Smart Caching

- Translations are cached automatically
- Cache persists across restarts
- Reduces API calls and improves speed
- Cache hit rate typically >80% after warmup

### Quality Modes

- **Speed:** Fastest processing, basic inpainting
- **Balanced:** Good quality/speed tradeoff (recommended)
- **Quality:** Best quality, uses AI inpainting for complex backgrounds

### Edge Case Handling

- Handles overlapping text (dropdowns, menus)
- Filters rapidly changing text (video subtitles)
- Preserves URLs, file extensions, code snippets
- Adapts font size for translation length mismatches

## OCR Engine (PaddleOCR vs EasyOCR)

- **Windows / Linux:** The app uses **PaddleOCR** first if installed, then falls back to **EasyOCR** if PaddleOCR fails or is unavailable.
- **macOS:** The app uses **EasyOCR only** by default to avoid a known crash. To try PaddleOCR on macOS, run:
  ```bash
  GLAZIER_MACOS_USE_PADDLE=1 uv run python main.py
  ```
  If the app crashes, keep using EasyOCR (default).

At startup you will see either **PaddleOCR initialized** or **EasyOCR initialized** (or on macOS, **Skipping PaddleOCR on macOS... Using EasyOCR**).

**Installation:** If you install this project using `uv sync` or `pip install -r requirements.txt`, both **PaddleOCR** and **EasyOCR** are installed automatically on supported platforms. For manual or advanced PaddleOCR setup (GPU builds, macOS-specific wheels), see the **OCR engine** section in `README.md`.

## Platform Notes (macOS / Linux)

### macOS

- **System tray:** Disabled by default. To enable: `GLAZIER_MACOS_TRAY=1 uv run python main.py`
- **Global hotkeys:** Disabled by default. To enable: `GLAZIER_MACOS_HOTKEYS=1 uv run python main.py`
- **OCR:** EasyOCR only by default. To use PaddleOCR: `GLAZIER_MACOS_USE_PADDLE=1 uv run python main.py` (may crash on some systems)
- **Display:** OpenCV window runs on the main thread (required by macOS)
- **Changing language:** Use the hidden dropdown (press `l`) or Settings; hotkey Ctrl+Shift+L only works if you set `GLAZIER_MACOS_HOTKEYS=1`

### Linux

- **Focused-window capture:** Requires **xdotool** (e.g. `sudo apt install xdotool` or `sudo dnf install xdotool`). Without it, focused-window mode falls back to full screen.
- Other behavior matches Windows (tray and hotkeys enabled by default; no extra flags required).

### Windows

- **System tray and global hotkeys:** Enabled by default; no extra setup required.
- **OCR:** Uses PaddleOCR (with EasyOCR fallback) as long as dependencies are installed via `uv sync` or `pip install -r requirements.txt`.
- **Display:** OpenCV window runs in its own thread; no special flags required.

For a complete list of optional macOS environment variables and more platform notes, see the `macOS` and `OCR engine` sections in `README.md`.

## Troubleshooting

### Application Won't Start

**Problem:** "Failed to initialize OCR"

**Solutions:**
1. Ensure Python 3.12+ is installed: `python --version`
2. Reinstall dependencies: `pip install --upgrade -r requirements.txt`
3. Check GPU drivers if using GPU mode
4. Try CPU mode by editing code (set `use_gpu=False`)

### Poor Performance

**Problem:** Low frame rate (<1 FPS)

**Solutions:**
1. Reduce capture interval in settings
2. Lower confidence threshold
3. Switch to "Speed" quality mode
4. Close other GPU-intensive applications
5. Check GPU memory usage

### Translation Not Working

**Problem:** Text not being translated

**Solutions:**
1. Check internet connection (required for translation API)
2. Verify target language (press `l` for hidden dropdown or use Settings)
3. Check OCR is detecting text (look for bounding boxes)
4. Lower confidence threshold if text is being filtered out
5. If using **focused window** capture, ensure the window you want translated is the active/focused window

### macOS: Crash, No Tray, or No Hotkeys

**Problem:** App crashes on start, or no system tray / hotkeys on macOS

**Solutions:**
1. **Crash:** Do not set `GLAZIER_MACOS_USE_PADDLE=1` unless you need PaddleOCR; the app uses EasyOCR by default to avoid crashes.
2. **No system tray:** Tray is disabled on macOS by default. Run with `GLAZIER_MACOS_TRAY=1` to enable (may trigger a crash on some systems).
3. **No global hotkeys:** Hotkeys are disabled on macOS by default. Run with `GLAZIER_MACOS_HOTKEYS=1` to enable. You can still use the display window keys: `l` for language, `q` to quit.

### Focused Window Not Working

**Problem:** Full screen is captured instead of the selected window

**Solutions:**
1. **macOS:** Grant **Accessibility** permission to Terminal (or the app you run) in System Settings → Privacy & Security → Accessibility.
2. **Linux:** Install **xdotool** (e.g. `sudo apt install xdotool`). Focused-window capture requires it.
3. Ensure the window you want is the **active/focused** window (click it) before capture.

### High Memory Usage

**Problem:** Application using too much memory

**Solutions:**
1. Clear translation cache: Delete `translation_cache.json`
2. Reduce cache size in code (default: 10,000 entries)
3. Restart application periodically
4. Check for memory leaks in logs

### GPU Out of Memory

**Problem:** "GPU memory high" warnings

**Solutions:**
1. Application automatically switches to CPU mode
2. Close other GPU applications
3. Reduce capture resolution (if supported)
4. Use CPU mode explicitly

### Rendering or "Division by Zero" Errors

**Problem:** Crashes or errors in text overlay (PIL/rendering)

**Note:** The app includes guards to prevent these: font sizes and bounding-box dimensions are clamped (minimum 1), and PIL `getbbox`/`draw.text` calls are wrapped with safe fallbacks. If you still see rendering errors, check `screen_translator.log`; the renderer falls back to simpler drawing when font metrics fail. On Apple Silicon, PyTorch MPS pin-memory warnings are suppressed automatically.

## Performance Tips

1. **First Minute:** Cache is warming up, expect slower performance
2. **After Warmup:** Cache hit rate improves, performance increases
3. **Static UI:** Best performance on static interfaces (menus, buttons)
4. **Video Content:** May skip frames on rapidly changing content
5. **Multiple Languages:** Switching languages clears cache (one-time slowdown)

## Advanced Usage

### Excluded Regions

You can exclude regions from translation by editing `app_config.json`:
```json
{
  "excluded_regions": [
    [100, 100, 200, 200]  // [x1, y1, x2, y2]
  ]
}
```

### Cache Management

- Cache file: `translation_cache.json`
- Automatically saves every 100 operations
- Loads on startup
- Can be manually deleted to clear cache

### Logging

- Log file: `screen_translator.log`
- Contains error details and performance metrics
- Rotates automatically (keeps last 7 days)

## Supported Languages

### Target Languages (15 supported)

English, Spanish, French, German, Italian, Portuguese, Russian, Japanese, Chinese, Korean, Arabic, Hindi, Bengali, Tamil, Telugu.

Use the **hidden language dropdown** (press `l` in the display window) or **Settings → Target Language** to choose. You can also cycle with **Ctrl+Shift+L** when hotkeys are enabled.

### Source Language (OCR)

Set **Source Language** in Settings to the language of the text on screen so OCR is tuned correctly:

- **Auto-detect:** Uses English OCR (default).
- **Hindi, Bengali, Tamil, Telugu:** OCR runs in that script plus English (mixed text supported).
- Other listed languages use the corresponding OCR model where supported.

## System Requirements

### Minimum
- Python 3.12+
- 8GB RAM
- CPU-only mode (slower but works)

### Recommended
- Python 3.12+
- 16GB RAM
- NVIDIA GPU (GTX 1060 or better)
- CUDA support for GPU acceleration

## Known Limitations

1. **First Run:** Initial OCR model download is large (~500MB)
2. **Internet Required:** Translation API requires internet connection
3. **GPU Memory:** Large screens may require more GPU memory
4. **Frame Rate:** Target is 2 FPS, may vary based on system
5. **Language Support:** OCR supports many languages; set Source Language in Settings for Hindi/Bengali/Tamil/Telugu etc.
6. **macOS:** PaddleOCR disabled by default; system tray and global hotkeys disabled by default (see Platform Notes)

## Getting Help

### Logs

Check `screen_translator.log` for detailed error information.

### Performance Stats

Press `f` in display window to see FPS counter. Performance stats are printed to console every 5 seconds.

### Common Issues

See Troubleshooting section above for common problems and solutions.

## Uninstallation

1. Stop the application
2. Delete the project directory
3. Optionally delete:
   - `app_config.json`
   - `translation_cache.json`
   - `screen_translator.log`

## License

[Add your license information here]

## Credits

Built with:
- PaddleOCR / EasyOCR for text detection
- Google Translate API for translation
- OpenCV for image processing
- LaMa for AI inpainting
- mss for screen capture
- And many other open-source libraries

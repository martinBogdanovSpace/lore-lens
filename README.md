# Word Explainer

Press a hotkey, drag a box over any text on screen (including games), click a word, and get a
Bulgarian explanation that understands the game's lore.

## First start
1. Run `dist\WordExplainer.exe` (or `.venv\Scripts\pythonw.exe main.py` from source).
2. Settings opens automatically. Paste your free Gemini API key (link: "Get a free key").
   Don't link a billing account to the Google project if you want to stay free.
3. Click **Show available models** and put the ones you want in the Models box,
   best first. When one runs out of free quota, the next one is used.
4. Save. The app now lives in the system tray (the gold **?** icon).

## Using it
| Action | How |
|---|---|
| Explain text | **Ctrl+Alt+E**, drag over the sentence, release |
| Pick a word | Click it. **Shift+click** another word to select a phrase |
| Re-ask the AI | **Ask again** (ignores the saved answer) |
| Copy | **Copy** |
| Close | **Esc**, **✕**, or click anywhere else |
| Move the popup | Drag its title line |
| Cancel a selection | **Esc** or right click |
| Switch game | Tray icon → Game profile |

Games: use **borderless windowed** mode; exclusive fullscreen can hide the overlay.

## Languages
Settings → Languages:
- **Text on screen:** any OCR language installed in Windows (add more in Windows Settings › Time & language ›
  Language & region). Works both ways, e.g. Bulgarian text explained in English.
- **Explain in:** 30 languages (list in `languages.py`).
- **Interface:** English and Bulgarian. "Automatic" follows the explanation language.
  To add a language, copy the `"en"` block in `i18n.py`, translate it, and add it to `UI_LANGUAGE_NAMES`.
  Missing lines fall back to English.

## Where answers come from
1. **Cache:** a word you looked up before (same profile) is instant and uses no quota.
2. **AI models,** in your order. A model that hits its limit is skipped:
   per-minute limit → for the time Google asks; daily limit → until midnight Pacific time (10:00 in Bulgaria).
   This is remembered across restarts (`quota_state.json`).
3. **Basic mode,** when every model is blocked, there's no key, or the AI is unreachable:
   dictionary definition + Google Translate, no lore. The popup footer says why.

## Files
| File | Job |
|---|---|
| `main.py` | App start, ties everything together, single-instance check |
| `hotkey.py` | System-wide hotkey (Windows RegisterHotKey) |
| `selector.py` | Freeze-frame overlay to drag a box |
| `capture.py` | Screenshots, monitor work areas, image cleanup, DPI fix |
| `ocr.py` | Windows built-in OCR → text + word positions |
| `popup.py` | Result window: clickable words + explanation |
| `service.py` | Cache → models → basic mode logic |
| `explain.py` | Gemini request and quota-error parsing |
| `quota.py` | Remembers blocked models and reset times |
| `cache.py` | Saved answers (`cache.json`) |
| `fallback.py` | Basic mode (dictionary + Google Translate) |
| `settings.py` / `settings_window.py` | `config.json` and the Settings window |
| `tray.py` / `autostart.py` | Tray icon and menu, "Start with Windows" |
| `test_pipeline.py` | Console test without UI |
| `build.bat` | Builds `dist\WordExplainer.exe` |

The packaged app keeps `config.json`, `cache.json`, `quota_state.json` and `app.log` next to the .exe.
If something goes wrong, check `app.log`.

## Rebuilding the .exe
Run `build.bat`. Run `dist\WordExplainer.exe --selftest` to check the build (result in `dist\app.log`).

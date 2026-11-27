# Lore Lens

Press a hotkey, drag a box over any text on screen (including games), click a word, and get its
meaning and translation in your language. No account, no API key.

## First start
1. Run `dist\LoreLens.exe` (or `.venv\Scripts\pythonw.exe main.py` from source).
2. The app lives in the system tray (the gold magnifying-glass icon). Right-click it → **Settings…**
   to choose the languages.

## Using it
| Action | How |
|---|---|
| Explain text | **Ctrl+Alt+E**, drag over the sentence, release |
| Pick a word | Click it. **Shift+click** another word to select a phrase |
| Names and game terms | **Search online** opens a web search for the selected word |
| Copy | **Copy** |
| Close | **Esc**, **✕**, or click anywhere else |
| Move the popup | Drag its title line |
| Cancel a selection | **Esc** or right click |

Games: use **borderless windowed** mode; exclusive fullscreen can hide the overlay.

## What you get for a word
- The word translated, its type (noun, verb…), and the dictionary meaning translated, with the original under it
- An example and synonyms when the dictionary has them
- The whole sentence translated

Words a dictionary doesn't know (names, game terms like *xenos*) still get the word and sentence
translation, plus the **Search online** button.

## Where the answers come from (all free, no key)
| Step | Service |
|---|---|
| Definition | [Free Dictionary API](https://dictionaryapi.dev), then [Wiktionary](https://en.wiktionary.org) (also for non-English text) |
| Translation | Google Translate's public endpoint, then [MyMemory](https://mymemory.translated.net) |
| Text recognition | Windows' built-in OCR, on your PC |

Only the selected word and its sentence are sent to these services. Lookups are saved in `cache.json`,
so a word looked up again is instant.

Google's endpoint is unofficial and rate-limits heavy use. If that happens, Lore Lens uses MyMemory for
10 minutes. MyMemory translates sentences well but single words less reliably.

## Languages
Settings → Languages:
- **Text on screen:** any OCR language installed in Windows (add more in Windows Settings › Time & language ›
  Language & region). Works both ways, e.g. Bulgarian text explained in English.
- **Explain in:** 30 languages (list in `languages.py`).
- **Interface:** English and Bulgarian. "Automatic" follows the explanation language.
  To add a language, copy the `"en"` block in `i18n.py`, translate it, and add it to `UI_LANGUAGE_NAMES`.
  Missing lines fall back to English.

## Files
| File | Job |
|---|---|
| `main.py` | App start, ties everything together, single-instance check |
| `hotkey.py` | System-wide hotkey (Windows RegisterHotKey) |
| `selector.py` | Freeze-frame overlay to drag a box |
| `capture.py` | Screenshots, monitor work areas, image cleanup, DPI fix |
| `ocr.py` | Windows built-in OCR → text + word positions |
| `popup.py` | Result window: clickable words + explanation |
| `service.py` | Cache → dictionary → translation |
| `dictionary.py` | Free Dictionary API and Wiktionary lookups |
| `translate.py` | Google Translate / MyMemory, with rate-limit handling |
| `cache.py` | Saved lookups (`cache.json`) |
| `settings.py` / `settings_window.py` | `config.json` and the Settings window |
| `i18n.py` / `languages.py` | Interface text and language lists |
| `tray.py` / `autostart.py` | Tray icon and menu, "Start with Windows" |
| `test_pipeline.py` | Console test without UI |
| `build.bat` | Builds `dist\LoreLens.exe` |

The packaged app keeps `config.json`, `cache.json` and `app.log` next to the .exe.
If something goes wrong, check `app.log`.

## Rebuilding the .exe
Run `build.bat`. Run `dist\LoreLens.exe --selftest` to check the build (result in `dist\app.log`).

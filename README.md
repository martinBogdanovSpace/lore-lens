# Lore Lens: Screen Translator & Dictionary for PC Games

![Lore Lens: drag over text on screen, click a word, get its meaning and translation](docs/social-preview.png)

**A free, lightweight on-screen translator and dictionary for Windows.** Made for lore-heavy games, works on any
English text on screen. Website: **[martinbogdanovspace.github.io/lore-lens](https://martinbogdanovspace.github.io/lore-lens/)**

Press a hotkey, drag a box over the text (dialogue, item descriptions, a web page), click a word, and get its
meaning and translation in your language, plus the whole sentence translated.

- **Lightweight:** one small `.exe`, nothing to install, sits quietly in the tray
- **Works in games:** reads the screen itself, so it works where you can't select or copy text
- **Free:** no account, no API key, no ads
- **30 languages** to translate into

[**⬇ Download the latest version**](../../releases/latest)

## Download
1. Open [**Releases**](../../releases/latest) and download `LoreLens.exe`. Windows 10 or 11, nothing to install.
2. Run it. Windows may say **"Windows protected your PC"** because the app isn't signed with a paid
   certificate: click **More info → Run anyway**. You only need to do this once.
3. The app lives in the system tray (the gold magnifying-glass icon). Right-click it → **Settings…**
   to choose the language for explanations (it starts in your Windows language) or change the hotkey.

Put the exe in its own folder (e.g. `Documents\LoreLens`): it keeps its settings next to itself. If that folder
can't be written (e.g. Program Files), settings go to `%LOCALAPPDATA%\LoreLens` instead.
To check the download, compare its SHA256 (`Get-FileHash LoreLens.exe`) with `LoreLens.exe.sha256` on the release.

From source: `.venv\Scripts\pythonw.exe main.py` (see *Rebuilding* below).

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

**Privacy:** screenshots never leave your PC; text recognition runs locally. Only the word you click and its
sentence are sent to the services above. No account, no tracking. Lookups are saved in `cache.json`, so a word
looked up again is instant.

Google's endpoint is unofficial and rate-limits heavy use. If that happens, Lore Lens uses MyMemory for
10 minutes. MyMemory translates sentences well but single words less reliably.

## Settings
- **Explain in:** the language you get translations in, 30 languages (list in `languages.py`).
  Choose English to get plain English definitions.
- **Hotkey:** click the box and press the new combination (it needs Ctrl, Alt or Shift).
- **Popup font size.**

Lore Lens reads English text on screen and its interface is in English. It uses Windows' English text
recognition, which comes with English; if it's missing, add English in Windows Settings › Time & language ›
Language & region.

## FAQ
**How do I translate text in a PC game?**
Run Lore Lens, press **Ctrl+Alt+E** in the game, drag a box over the dialogue and click any word. A popup shows
the word's meaning, its translation and the whole sentence translated.

**Is it free? Do I need an API key?**
Yes, it's free and open source. No account and no API key: it uses free dictionaries and translation services.

**Does it work in fullscreen games?**
In borderless windowed mode, which most games offer. Exclusive fullscreen can hide the selection overlay.

**Does it send screenshots anywhere?**
No. Text recognition runs on your PC. Only the word you click and its sentence are looked up online.

**Why does Windows say "Windows protected your PC"?**
The app isn't signed with a paid certificate. Click **More info → Run anyway**. The code is public and every
release has a SHA256 checksum.

**Does it only work in games?**
No. It reads anything on screen: browsers, PDFs, video subtitles, apps and images, including text you can't
select or copy.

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
| `i18n.py` / `languages.py` | Interface text and the explanation languages |
| `tray.py` / `autostart.py` | Tray icon and menu, "Start with Windows" |
| `test_pipeline.py` | Console test without UI |
| `build.bat` | Builds `dist\LoreLens.exe` |
| `docs/` | The website (GitHub Pages) and the social preview image |

The packaged app keeps `config.json`, `cache.json` and `app.log` next to the .exe.
If something goes wrong, check `app.log`.

## Rebuilding the .exe
Setup once: `py -3.12 -m venv .venv` then `.venv\Scripts\python.exe -m pip install -r requirements.txt`.

Run `build.bat`. Run `dist\LoreLens.exe --selftest` to check the build (result in `dist\app.log`).

## Publishing a release
Push a version tag and GitHub builds the exe and publishes it under Releases:
```
git tag v1.0.0
git push origin v1.0.0
```
The **Actions** tab → *Build and release* → **Run workflow** builds a test exe without publishing it.

## License
[MIT](LICENSE): free to use, change and share; keep the copyright notice.
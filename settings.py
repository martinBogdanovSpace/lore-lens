"""Loads/saves config.json."""
import copy
import ctypes
import json
import logging
import os
import sys
from pathlib import Path

from languages import EXPLANATION_LANGUAGES

log = logging.getLogger(__name__)


def _writable(folder: Path) -> bool:
    probe = folder / ".lorelens_write_test"
    try:
        probe.write_text("", encoding="utf-8")
        probe.unlink()
        return True
    except OSError:
        return False


def _app_dir() -> Path:
    """Next to this file from source. Packaged: next to the .exe (portable), or in
    %LOCALAPPDATA%\\LoreLens when that folder can't be written (e.g. Program Files)."""
    if not getattr(sys, "frozen", False):
        return Path(__file__).resolve().parent
    exe_dir = Path(sys.executable).parent
    if _writable(exe_dir):
        return exe_dir
    data = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "LoreLens"
    data.mkdir(parents=True, exist_ok=True)
    return data


APP_DIR = _app_dir()
CONFIG_PATH = APP_DIR / "config.json"


def _windows_language() -> str:
    """Explanation language matching the Windows language setting, e.g. 'Bulgarian'; English if not listed."""
    try:
        buf = ctypes.create_unicode_buffer(85)
        if ctypes.windll.kernel32.GetUserDefaultLocaleName(buf, 85):
            tag = buf.value.lower()  # e.g. 'bg-bg', 'zh-cn'
            for name, code in EXPLANATION_LANGUAGES.items():
                if code.lower() == tag or code.lower() == tag.split("-")[0]:
                    return name
    except (AttributeError, OSError):
        pass
    return "English"


DEFAULT_CONFIG = {
    "explanation_language": _windows_language(),
    "source_language": "en-US",  # Windows OCR language tag of the text on screen
    "ui_language": "auto",  # "auto" = same as explanation language when translated
    "hotkey": "ctrl+alt+e",
    "font_size": 11,
    "ocr": {"upscale": 2},
}
# Settings from the old AI version; removed on load (this also deletes the old API key).
OBSOLETE_KEYS = ("api_key", "models", "active_profile", "profiles", "fallback_language_code")


def load_config() -> dict:
    if not CONFIG_PATH.exists():
        save_config(DEFAULT_CONFIG)
        return copy.deepcopy(DEFAULT_CONFIG)
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            config = json.load(f)
        if not isinstance(config, dict):
            raise ValueError("config.json is not an object")
    except (OSError, ValueError) as e:  # damaged file: keep a copy, start with defaults
        log.warning("config.json unreadable (%s); starting with defaults", e)
        try:
            CONFIG_PATH.replace(CONFIG_PATH.with_name("config.broken.json"))
        except OSError:
            pass
        save_config(DEFAULT_CONFIG)
        return copy.deepcopy(DEFAULT_CONFIG)
    changed = False
    for key in OBSOLETE_KEYS:
        if key in config:
            del config[key]
            changed = True
    for key, value in DEFAULT_CONFIG.items():  # fill in settings added in newer versions
        if key not in config:
            config[key] = copy.deepcopy(value)
            changed = True
    if changed:
        save_config(config)
    return config


def save_config(config: dict) -> None:
    tmp = CONFIG_PATH.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
    tmp.replace(CONFIG_PATH)

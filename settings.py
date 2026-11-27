"""Loads/saves config.json."""
import copy
import json
import sys
from pathlib import Path

# Next to the .exe when packaged, next to this file when run from source.
APP_DIR = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
CONFIG_PATH = APP_DIR / "config.json"

DEFAULT_CONFIG = {
    "explanation_language": "Bulgarian",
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
    with open(CONFIG_PATH, encoding="utf-8") as f:
        config = json.load(f)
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

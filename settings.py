"""Loads/saves config.json and exposes the values the rest of the app needs."""
import copy
import json
import os
import sys
from pathlib import Path

# Next to the .exe when packaged, next to this file when run from source.
APP_DIR = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
CONFIG_PATH = APP_DIR / "config.json"

ROGUE_TRADER_CONTEXT = (
    "Warhammer 40,000: Rogue Trader, a story-heavy CRPG by Owlcat Games. Setting: the grimdark far future "
    "of the Imperium of Man, in the Koronus Expanse. The player is a Rogue Trader (the Lord Captain) who leads "
    "a noble dynasty and a voidship. When a word is a Warhammer 40k lore term, explain what it means in the "
    "40k universe."
)

DEFAULT_CONFIG = {
    "api_key": "",
    "models": ["gemini-flash-latest", "gemini-flash-lite-latest"],
    "explanation_language": "Bulgarian",
    "source_language": "en-US",  # Windows OCR language tag of the text on screen
    "ui_language": "auto",  # "auto" = same as explanation language when translated
    "hotkey": "ctrl+alt+e",
    "font_size": 11,
    "active_profile": "Rogue Trader",
    "profiles": {
        "General": {"context": "", "glossary": ""},
        "Rogue Trader": {"context": ROGUE_TRADER_CONTEXT, "glossary": "Lord Captain = the player character"},
    },
    "ocr": {"upscale": 2},
}


def load_config() -> dict:
    if not CONFIG_PATH.exists():
        save_config(DEFAULT_CONFIG)
        return copy.deepcopy(DEFAULT_CONFIG)
    with open(CONFIG_PATH, encoding="utf-8") as f:
        config = json.load(f)
    for key, value in DEFAULT_CONFIG.items():  # fill in settings added in newer versions
        config.setdefault(key, copy.deepcopy(value))
    # older format: profile was just a context string
    for name, profile in list(config["profiles"].items()):
        if isinstance(profile, str):
            config["profiles"][name] = {"context": profile, "glossary": ""}
    if config["active_profile"] not in config["profiles"]:
        config["active_profile"] = next(iter(config["profiles"]))
    return config


def save_config(config: dict) -> None:
    tmp = CONFIG_PATH.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
    tmp.replace(CONFIG_PATH)


def get_api_key(config: dict) -> str:
    """API key from the GEMINI_API_KEY environment variable, or from config.json."""
    key = os.environ.get("GEMINI_API_KEY") or config.get("api_key", "")
    if not key:
        from i18n import t
        raise RuntimeError(t("missing_key"))
    return key


def get_game_context(config: dict) -> str:
    """Active profile's context plus its glossary, as one text for the AI."""
    profile = config["profiles"].get(config.get("active_profile"), {})
    context = profile.get("context", "").strip()
    glossary = profile.get("glossary", "").strip()
    if glossary:
        context += "\nGlossary (use these meanings when they apply):\n" + glossary
    return context

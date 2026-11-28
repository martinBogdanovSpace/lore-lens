"""Interface text (English). Kept in one place so the wording is easy to change."""

STRINGS: dict[str, str] = {
    # tray / notifications
    "explain_text": "Explain text", "settings": "Settings…", "autostart": "Start with Windows", "quit": "Quit",
    "running": "Running. Press {hotkey} to explain text.",
    "hotkey_taken": "Hotkey {hotkey} is used by another program. Change it in Settings.",
    "capture_failed": "Could not capture the screen. Is the game in exclusive fullscreen? "
                      "Try borderless windowed mode.",
    "ocr_failed": "Text recognition failed: {error}",
    "autostart_failed": "Could not change autostart: {error}",
    "already_running": "Lore Lens is already running (see the tray icon).",
    # selection + popup
    "selector_hint": "Drag over the text  ·  Esc to cancel",
    "popup_hint": "Click a word  ·  Shift+click to select a phrase  ·  Esc to close",
    "no_text": "No text found in the selected area.",
    "looking_up": "Looking up…", "meaning": "Meaning", "example": "Example", "synonyms": "Synonyms",
    "sentence": "Sentence",
    "not_found": "Not in the dictionary. It may be a name or a game term; try Search online.",
    "copy": "Copy", "copied": "Copied ✓", "search_online": "Search online",
    "source": "Source: {name}", "from_cache": "saved answer", "scroll_more": "scroll for more ↓",
    "offline": "Can't reach the dictionary. Check your internet connection.",
    "lookup_failed": "Could not look this up: {error}",
    # settings window
    "s_title": "Lore Lens — Settings", "s_expl_lang": "Explain in",
    "s_hotkey": "Hotkey", "s_hotkey_hint": "Click the box, then press the new keys",
    "s_hotkey_press": "Press keys…  (Esc to cancel)", "s_hotkey_need_mod": "Add Ctrl, Alt or Shift",
    "s_font": "Popup font size", "s_save": "Save", "s_cancel": "Cancel",
}


def t(key: str, **values) -> str:
    text = STRINGS.get(key, key)
    return text.format(**values) if values else text

"""Interface text in several languages. Add a language by adding a dict to STRINGS.

Missing keys fall back to English, so a partial translation is fine.
"""
from languages import translate_code

STRINGS: dict[str, dict[str, str]] = {
    "en": {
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
        "source": "Source: {name}", "from_cache": "saved answer",
        "offline": "Can't reach the dictionary. Check your internet connection.",
        "lookup_failed": "Could not look this up: {error}",
        # settings window
        "s_title": "Lore Lens — Settings", "s_languages": "Languages",
        "s_text_lang": "Text on screen", "s_expl_lang": "Explain in", "s_ui_lang": "Interface",
        "s_text_lang_hint": "More text languages: Windows Settings › Time & language › Language & region",
        "s_hotkey": "Hotkey", "s_font": "Popup font size",
        "s_save": "Save", "s_cancel": "Cancel", "s_auto": "Automatic",
    },
    "bg": {
        "explain_text": "Обясни текст", "settings": "Настройки…", "autostart": "Стартирай с Windows", "quit": "Изход",
        "running": "Работи. Натисни {hotkey}, за да обясниш текст.",
        "hotkey_taken": "Комбинацията {hotkey} се ползва от друга програма. Смени я в Настройки.",
        "capture_failed": "Екранът не може да се заснеме. Играта на цял екран ли е? "
                          "Пробвай режим „прозорец без рамка“.",
        "ocr_failed": "Разпознаването на текст се провали: {error}",
        "autostart_failed": "Не може да се промени автоматичното стартиране: {error}",
        "already_running": "Lore Lens вече работи (виж иконата в трея).",
        "selector_hint": "Плъзни върху текста  ·  Esc за отказ",
        "popup_hint": "Кликни дума  ·  Shift+клик за фраза  ·  Esc за затваряне",
        "no_text": "Не е намерен текст в избраната област.",
        "looking_up": "Търся…", "meaning": "Значение", "example": "Пример", "synonyms": "Синоними",
        "sentence": "Изречение",
        "not_found": "Няма я в речника. Може да е име или термин от играта; пробвай „Търси онлайн“.",
        "copy": "Копирай", "copied": "Копирано ✓", "search_online": "Търси онлайн",
        "source": "Източник: {name}", "from_cache": "запазен отговор",
        "offline": "Няма връзка с речника. Провери интернет връзката.",
        "lookup_failed": "Търсенето не успя: {error}",
        "s_title": "Lore Lens — Настройки", "s_languages": "Езици",
        "s_text_lang": "Текст на екрана", "s_expl_lang": "Обяснение на", "s_ui_lang": "Интерфейс",
        "s_text_lang_hint": "Още езици: Настройки на Windows › Час и език › Език и регион",
        "s_hotkey": "Клавишна комбинация", "s_font": "Размер на шрифта",
        "s_save": "Запази", "s_cancel": "Отказ", "s_auto": "Автоматично",
    },
}

UI_LANGUAGE_NAMES = {"auto": None, "en": "English", "bg": "Български"}

_current = "en"


def set_language(config: dict) -> None:
    """'auto' = the explanation language if the interface is translated into it, else English."""
    global _current
    choice = config.get("ui_language", "auto")
    if choice == "auto":
        choice = translate_code(config.get("explanation_language", "English"))
    _current = choice if choice in STRINGS else "en"


def t(key: str, **values) -> str:
    text = STRINGS.get(_current, {}).get(key) or STRINGS["en"].get(key, key)
    return text.format(**values) if values else text

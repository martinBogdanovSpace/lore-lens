"""Interface text in several languages. Add a language by adding a dict to STRINGS.

Missing keys fall back to English, so a partial translation is fine.
"""
from languages import translate_code

STRINGS: dict[str, dict[str, str]] = {
    "en": {
        # tray / notifications
        "explain_text": "Explain text", "game_profile": "Game profile", "settings": "Settings…",
        "autostart": "Start with Windows", "quit": "Quit",
        "running": "Running. Press {hotkey} to explain text.",
        "hotkey_taken": "Hotkey {hotkey} is used by another program. Change it in Settings.",
        "capture_failed": "Could not capture the screen. Is the game in exclusive fullscreen? "
                          "Try borderless windowed mode.",
        "ocr_failed": "Text recognition failed: {error}",
        "autostart_failed": "Could not change autostart: {error}",
        "already_running": "Word Explainer is already running (see the tray icon).",
        # selection + popup
        "selector_hint": "Drag over the text  ·  Esc to cancel",
        "popup_hint": "Click a word  ·  Shift+click to select a phrase  ·  Esc to close",
        "no_text": "No text found in the selected area.",
        "thinking": "Thinking…", "meaning": "Meaning", "in_game": "In the game", "example": "Example",
        "copy": "Copy", "copied": "Copied ✓", "ask_again": "Ask again",
        "via": "via {model}", "saved_answer": "saved answer from {model}", "basic_mode": "basic mode (no AI)",
        # service reasons
        "no_key": "no API key set",
        "limits_reached": "AI limits reached, next model free at {time}",
        "unreachable": "AI unreachable (internet?)",
        "ai_error": "AI error: {error}", "no_models": "no AI models configured",
        "key_rejected": "Your API key was rejected. Check it in Settings.",
        "basic_failed": "{reason}, and basic mode failed too ({error}).",
        "missing_key": "No Gemini API key set. Open Settings (tray icon) and paste your key.",
        # settings window
        "s_title": "Word Explainer — Settings", "s_ai": "AI", "s_api_key": "Gemini API key", "s_show": "Show",
        "s_get_key": "Get a free key", "s_models": "Models\n(one per line,\nfirst = preferred)",
        "s_show_models": "Show available models", "s_languages": "Languages",
        "s_text_lang": "Text on screen", "s_expl_lang": "Explain in", "s_ui_lang": "Interface",
        "s_text_lang_hint": "More text languages: Windows Settings › Time & language › Language & region",
        "s_controls": "Controls", "s_hotkey": "Hotkey", "s_font": "Popup font size",
        "s_profile": "Game profile", "s_new": "New", "s_delete": "Delete", "s_context": "Game context",
        "s_glossary": "Glossary\n(term = meaning,\none per line)",
        "s_tip": "Tip: 2–5 sentences is enough. It's sent with every lookup.",
        "s_save": "Save", "s_cancel": "Cancel", "s_new_title": "New profile", "s_game_name": "Game name:",
        "s_exists": "'{name}' already exists.", "s_need_one": "You need at least one profile.",
        "s_delete_q": "Delete '{name}'?", "s_paste_key": "Paste your API key first.",
        "s_models_title": "Models your key can use",
        "s_models_help": "Copy the names you want into the Models box (first = preferred).",
        "s_no_models": "(no models found)", "s_list_failed": "Could not list models:\n{error}",
        "s_add_model": "Add at least one model name.", "s_auto": "Automatic",
    },
    "bg": {
        "explain_text": "Обясни текст", "game_profile": "Профил на игра", "settings": "Настройки…",
        "autostart": "Стартирай с Windows", "quit": "Изход",
        "running": "Работи. Натисни {hotkey}, за да обясниш текст.",
        "hotkey_taken": "Комбинацията {hotkey} се ползва от друга програма. Смени я в Настройки.",
        "capture_failed": "Екранът не може да се заснеме. Играта на цял екран ли е? "
                          "Пробвай режим „прозорец без рамка“.",
        "ocr_failed": "Разпознаването на текст се провали: {error}",
        "autostart_failed": "Не може да се промени автоматичното стартиране: {error}",
        "already_running": "Word Explainer вече работи (виж иконата в трея).",
        "selector_hint": "Плъзни върху текста  ·  Esc за отказ",
        "popup_hint": "Кликни дума  ·  Shift+клик за фраза  ·  Esc за затваряне",
        "no_text": "Не е намерен текст в избраната област.",
        "thinking": "Мисля…", "meaning": "Значение", "in_game": "В играта", "example": "Пример",
        "copy": "Копирай", "copied": "Копирано ✓", "ask_again": "Попитай пак",
        "via": "чрез {model}", "saved_answer": "запазен отговор от {model}", "basic_mode": "основен режим (без ИИ)",
        "no_key": "няма API ключ",
        "limits_reached": "лимитите на ИИ са изчерпани, следващ модел в {time}",
        "unreachable": "няма връзка с ИИ (интернет?)",
        "ai_error": "грешка на ИИ: {error}", "no_models": "няма зададени ИИ модели",
        "key_rejected": "API ключът е отхвърлен. Провери го в Настройки.",
        "basic_failed": "{reason}, а основният режим също не успя ({error}).",
        "missing_key": "Няма Gemini API ключ. Отвори Настройки (иконата в трея) и постави ключа си.",
        "s_title": "Word Explainer — Настройки", "s_ai": "ИИ", "s_api_key": "Gemini API ключ",
        "s_show": "Покажи", "s_get_key": "Безплатен ключ",
        "s_models": "Модели\n(по един на ред,\nпървият е основен)",
        "s_show_models": "Покажи наличните модели", "s_languages": "Езици",
        "s_text_lang": "Текст на екрана", "s_expl_lang": "Обяснение на", "s_ui_lang": "Интерфейс",
        "s_text_lang_hint": "Още езици: Настройки на Windows › Час и език › Език и регион",
        "s_controls": "Управление", "s_hotkey": "Клавишна комбинация", "s_font": "Размер на шрифта",
        "s_profile": "Профил на игра", "s_new": "Нов", "s_delete": "Изтрий", "s_context": "Контекст на играта",
        "s_glossary": "Речник\n(термин = значение,\nпо един на ред)",
        "s_tip": "Съвет: 2–5 изречения са достатъчни. Изпращат се при всяко търсене.",
        "s_save": "Запази", "s_cancel": "Отказ", "s_new_title": "Нов профил", "s_game_name": "Име на играта:",
        "s_exists": "„{name}“ вече съществува.", "s_need_one": "Трябва да има поне един профил.",
        "s_delete_q": "Да изтрия ли „{name}“?", "s_paste_key": "Първо постави API ключа си.",
        "s_models_title": "Модели, достъпни с твоя ключ",
        "s_models_help": "Копирай желаните имена в полето Модели (първият е основен).",
        "s_no_models": "(няма намерени модели)", "s_list_failed": "Моделите не могат да се заредят:\n{error}",
        "s_add_model": "Добави поне един модел.", "s_auto": "Автоматично",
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

"""Looks up a word: cache -> dictionary -> translation of word, definition and sentence."""
import logging
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from typing import Callable

import requests

from cache import Cache
from dictionary import DictionaryUnavailable, lookup
from i18n import t
from languages import ocr_tag_to_translate_code, translate_code
from settings import APP_DIR
from translate import translate, translate_lines

log = logging.getLogger(__name__)


@dataclass
class Result:
    word: str
    translation: str = ""  # the word in the explanation language
    part_of_speech: str = ""
    meaning: str = ""  # definition, translated
    meaning_original: str = ""  # definition as the dictionary wrote it
    example: str = ""
    synonyms: list[str] = field(default_factory=list)
    found: bool = False  # False = not in the dictionary (names, game terms…)
    source: str = ""  # which dictionary
    sentence_translation: str = ""
    from_cache: bool = False


class ExplainService:
    def __init__(self, get_config: Callable[[], dict], run_in_ui: Callable):
        self.get_config = get_config
        self.run_in_ui = run_in_ui
        self.cache = Cache(APP_DIR / "cache.json")
        self._sentences: dict[str, str] = {}  # sentence translations, this session only
        self._pool = ThreadPoolExecutor(max_workers=4)

    def explain_async(self, word: str, sentence: str, callback: Callable) -> None:
        """Runs in a background thread; callback(result, error_message) runs on the UI thread."""
        def work():
            try:
                result, error = self.explain(word, sentence), None
            except Exception as e:  # noqa: BLE001 - show any failure in the popup
                log.exception("lookup failed")
                result, error = None, self._error_text(e)
            self.run_in_ui(callback, result, error)
        threading.Thread(target=work, daemon=True).start()

    @staticmethod
    def _error_text(e: Exception) -> str:
        if isinstance(e, (DictionaryUnavailable, requests.ConnectionError, requests.Timeout)):
            return t("offline")
        return t("lookup_failed", error=e)

    def explain(self, word: str, sentence: str) -> Result:
        config = self.get_config()
        target = translate_code(config["explanation_language"])
        source = ocr_tag_to_translate_code(config.get("source_language", "en-US"))
        same_language = target.split("-")[0] == source.split("-")[0]
        key = Cache.key(source, target, word)

        # The sentence translation doesn't depend on the dictionary, so start it right away in parallel.
        need_sentence = (not same_language and sentence and sentence.strip().lower() != word.strip().lower()
                         and sentence not in self._sentences)
        sentence_job = self._pool.submit(translate, sentence, target, source) if need_sentence else None

        hit = self.cache.get(key)
        if hit:
            result = Result(**hit, from_cache=True)
        else:
            entry = lookup(word, source.split("-")[0])
            result = Result(word=word)
            if entry:
                result = Result(word=entry.word, part_of_speech=entry.part_of_speech,
                                meaning_original=entry.definition, example=entry.example,
                                synonyms=entry.synonyms, found=True, source=entry.source)
            if same_language:
                result.meaning = result.meaning_original
            else:
                texts = [result.word] + ([result.meaning_original] if result.found else [])
                translated = translate_lines(texts, target, source)
                result.translation = translated[0]
                if result.found:
                    result.meaning = translated[1]
            self.cache.put(key, {k: v for k, v in asdict(result).items()
                                 if k not in ("sentence_translation", "from_cache")})

        if sentence_job:
            self._sentences[sentence] = sentence_job.result()
        if not same_language and sentence in self._sentences:
            result.sentence_translation = self._sentences[sentence]
        return result

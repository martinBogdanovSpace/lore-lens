"""Decides where an explanation comes from: cache -> AI models in order -> basic mode."""
import datetime as dt
import logging
import threading
from typing import Callable

from cache import Cache
from explain import Explainer, ExplainError, Explanation
from fallback import basic_explain
from i18n import t
from languages import ocr_tag_to_translate_code, translate_code
from ocr import language_name
from quota import QuotaTracker
from settings import APP_DIR, get_api_key, get_game_context

log = logging.getLogger(__name__)
SERVER_ERROR_COOLDOWN = 30  # seconds to skip a model that is overloaded (5xx)
MISSING_MODEL_COOLDOWN = 6 * 3600  # model name doesn't exist (404)


class ExplainService:
    def __init__(self, get_config: Callable[[], dict], run_in_ui: Callable):
        self.get_config = get_config
        self.run_in_ui = run_in_ui
        self.cache = Cache(APP_DIR / "cache.json")
        self.quota = QuotaTracker(APP_DIR / "quota_state.json")
        self._explainer: Explainer | None = None
        self._explainer_key: tuple | None = None

    def explain_async(self, word: str, sentence: str, callback: Callable, refresh: bool = False) -> None:
        """Runs in a background thread; callback(explanation, error_message) runs on the UI thread."""
        def work():
            try:
                result, error = self.explain(word, sentence, refresh), None
            except Exception as e:  # noqa: BLE001 - show any failure in the popup
                log.exception("explain failed")
                result, error = None, str(e)
            self.run_in_ui(callback, result, error)
        threading.Thread(target=work, daemon=True).start()

    def _get_explainer(self, api_key: str, language: str, source: str) -> Explainer:
        if self._explainer_key != (api_key, language, source):
            self._explainer = Explainer(api_key, language, source)
            self._explainer_key = (api_key, language, source)
        return self._explainer

    def explain(self, word: str, sentence: str, refresh: bool = False) -> Explanation:
        config = self.get_config()
        language = config["explanation_language"]
        source_tag = config.get("source_language", "en-US")
        key = Cache.key(config["active_profile"], f"{source_tag}>{language}", word)
        if not refresh and (hit := self.cache.get(key)):
            fields = {k: v for k, v in hit.items() if k != "model"}
            return Explanation(**fields, source="cache", note=t("saved_answer", model=hit.get("model", "AI")))

        models: list[str] = config["models"]
        reason = ""
        try:
            explainer = self._get_explainer(get_api_key(config), language, language_name(source_tag))
        except RuntimeError:
            explainer, reason = None, t("no_key")

        if explainer:
            context = get_game_context(config)
            last_error = None
            for model in models:
                if self.quota.is_blocked(model):
                    continue
                try:
                    result = explainer.explain(word, sentence, context, model)
                except ExplainError as e:
                    last_error = e
                    log.warning("%s failed (%s): %s", model, e.status, e)
                    if e.is_quota:
                        self.quota.block(model, daily=e.is_daily, seconds=e.retry_after)
                    elif e.status in (401, 403) or (e.status == 400 and "api key" in str(e).lower()):
                        raise ExplainError(t("key_rejected"), e.status) from e
                    elif e.status == 404:
                        self.quota.block(model, seconds=MISSING_MODEL_COOLDOWN)
                    elif e.status and e.status >= 500:
                        self.quota.block(model, seconds=SERVER_ERROR_COOLDOWN)
                    continue
                except Exception as e:  # noqa: BLE001 - network problems
                    log.warning("network error with %s: %s", model, e)
                    reason = t("unreachable")
                    break
                self.cache.put(key, result.as_cache_entry())
                return result
            else:
                until = self.quota.earliest_unblock(models)
                if until:
                    reason = t("limits_reached", time=dt.datetime.fromtimestamp(until).strftime("%H:%M"))
                elif last_error:
                    reason = t("ai_error", error=last_error)
                else:
                    reason = t("no_models")

        try:
            return basic_explain(word, sentence, translate_code(language),
                                 ocr_tag_to_translate_code(source_tag), note=reason)
        except Exception as e:  # noqa: BLE001
            raise ExplainError(t("basic_failed", reason=reason[:1].upper() + reason[1:], error=e)) from e

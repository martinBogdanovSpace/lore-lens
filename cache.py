"""Saves explanations so a word looked up again is instant and uses no quota."""
import json
import threading
from pathlib import Path

MAX_ENTRIES = 5000


class Cache:
    def __init__(self, path: Path):
        self.path = path
        self._lock = threading.Lock()
        try:
            self._data: dict[str, dict] = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self._data = {}

    @staticmethod
    def key(profile: str, language: str, word: str) -> str:
        return f"{profile}|{language}|{' '.join(word.lower().split())}"

    def get(self, key: str) -> dict | None:
        return self._data.get(key)

    def put(self, key: str, entry: dict) -> None:
        with self._lock:
            self._data.pop(key, None)
            self._data[key] = entry  # newest last
            while len(self._data) > MAX_ENTRIES:
                self._data.pop(next(iter(self._data)))
            tmp = self.path.with_suffix(".tmp")
            try:
                tmp.write_text(json.dumps(self._data, ensure_ascii=False, indent=1), encoding="utf-8")
                tmp.replace(self.path)
            except OSError:
                pass

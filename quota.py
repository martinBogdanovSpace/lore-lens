"""Remembers which models hit their free-tier limit and until when (survives restarts)."""
import datetime as dt
import json
import threading
import time
from pathlib import Path
from zoneinfo import ZoneInfo

PACIFIC = ZoneInfo("America/Los_Angeles")  # Google resets daily quotas at midnight Pacific time
DEFAULT_COOLDOWN = 60  # seconds, when Google doesn't say how long to wait


def next_pacific_midnight(now: float | None = None) -> float:
    current = dt.datetime.fromtimestamp(now if now is not None else time.time(), PACIFIC)
    tomorrow = current.date() + dt.timedelta(days=1)
    return dt.datetime.combine(tomorrow, dt.time.min, tzinfo=PACIFIC).timestamp()


class QuotaTracker:
    def __init__(self, path: Path):
        self.path = path
        self._lock = threading.Lock()
        try:
            self._blocked: dict[str, float] = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self._blocked = {}

    def is_blocked(self, model: str) -> bool:
        return self._blocked.get(model, 0) > time.time()

    def block(self, model: str, daily: bool = False, seconds: float | None = None) -> None:
        until = next_pacific_midnight() if daily else time.time() + (seconds or DEFAULT_COOLDOWN)
        with self._lock:
            self._blocked[model] = until
            now = time.time()
            self._blocked = {m: t for m, t in self._blocked.items() if t > now}  # drop expired
            try:
                self.path.write_text(json.dumps(self._blocked, indent=2), encoding="utf-8")
            except OSError:
                pass

    def earliest_unblock(self, models: list[str]) -> float | None:
        times = [self._blocked[m] for m in models if self.is_blocked(m)]
        return min(times) if times else None

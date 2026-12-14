import threading
import time

from app.config import settings
from app.core.base_engine import BaseEngine


class ModelManager:
    def __init__(
        self,
        max_ram_gb: float | None = None,
        idle_seconds: float | None = None,
    ) -> None:
        self._engines: dict[str, BaseEngine] = {}
        self._last_used: dict[str, float] = {}
        self._lock = threading.RLock()
        self._max_ram_gb = (
            settings.max_loaded_ram_gb
            if max_ram_gb is None
            else max_ram_gb
        )
        self._idle_seconds = (
            settings.idle_unload_seconds
            if idle_seconds is None
            else idle_seconds
        )

    def register(self, engine: BaseEngine) -> None:
        with self._lock:
            self._engines[engine.name] = engine

    def get(self, name: str) -> BaseEngine:
        with self._lock:
            engine = self._engines[name]
            self.unload_idle()
            if not engine.is_loaded:
                self._make_room(engine)
                engine.load()
            self._last_used[name] = time.monotonic()
            return engine

    def loaded_names(self) -> list[str]:
        with self._lock:
            return [name for name, engine in self._engines.items() if engine.is_loaded]

    def loaded_ram_gb(self) -> float:
        with self._lock:
            return sum(
                self._engines[name].estimated_ram_gb
                for name in self.loaded_names()
            )

    def unload_idle(self) -> None:
        with self._lock:
            now = time.monotonic()
            for name in self.loaded_names():
                if now - self._last_used.get(name, now) > self._idle_seconds:
                    self._unload(name)

    def unload_all(self) -> None:
        with self._lock:
            for name in self.loaded_names():
                self._unload(name)

    def _make_room(self, incoming: BaseEngine) -> None:
        while (
            self.loaded_ram_gb() + incoming.estimated_ram_gb
            > self._max_ram_gb
        ):
            candidates = [
                name
                for name in self.loaded_names()
                if name != incoming.name
            ]
            if not candidates:
                break
            oldest = min(
                candidates,
                key=lambda name: self._last_used.get(name, 0.0),
            )
            self._unload(oldest)

    def _unload(self, name: str) -> None:
        self._engines[name].unload()
        self._last_used.pop(name, None)

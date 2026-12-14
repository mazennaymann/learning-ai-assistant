import time

from app.core.base_engine import BaseEngine
from app.core.model_manager import ModelManager


class FakeEngine(BaseEngine):
    def __init__(self, name: str, ram: float) -> None:
        super().__init__()
        self.name = name
        self.estimated_ram_gb = ram
        self.load_calls = 0
        self.unload_calls = 0

    def load(self) -> None:
        self.load_calls += 1
        self._loaded = True

    def unload(self) -> None:
        self.unload_calls += 1
        self._loaded = False


def make(max_ram: float = 10, idle: float = 100):
    manager = ModelManager(
        max_ram_gb=max_ram,
        idle_seconds=idle,
    )
    a, b = FakeEngine("a", 3), FakeEngine("b", 3)
    manager.register(a)
    manager.register(b)
    return manager, a, b


def test_lazy_load():
    manager, a, _ = make()
    assert not a.is_loaded
    manager.get("a")
    assert a.is_loaded


def test_no_double_load():
    manager, a, _ = make()
    manager.get("a")
    manager.get("a")
    assert a.load_calls == 1


def test_evicts_oldest_when_over_budget():
    manager, a, b = make(max_ram=5)
    manager.get("a")
    manager.get("b")
    assert not a.is_loaded
    assert b.is_loaded


def test_unloads_idle_engines():
    manager, a, b = make(idle=0.05)
    manager.get("a")
    time.sleep(0.1)
    manager.get("b")
    assert not a.is_loaded
    assert b.is_loaded


def test_unload_all():
    manager, a, b = make()
    manager.get("a")
    manager.get("b")
    manager.unload_all()
    assert manager.loaded_names() == []

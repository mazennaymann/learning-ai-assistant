from abc import ABC, abstractmethod


class BaseEngine(ABC):
    name: str = "base"
    estimated_ram_gb: float = 0.0

    def __init__(self) -> None:
        self._loaded = False

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    @abstractmethod
    def load(self) -> None:
        ...

    @abstractmethod
    def unload(self) -> None:
        ...

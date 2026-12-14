import json
from collections import deque
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class Pair:
    src_lang: str
    tgt_lang: str
    source: str
    target: str


class TranslationContext:
    def __init__(
        self,
        path: Path | None = None,
        max_pairs: int = 20,
    ) -> None:
        self._path = path
        self._pairs: deque[Pair] = deque(maxlen=max_pairs)
        self._load()

    def _load(self) -> None:
        if self._path is None or not self._path.exists():
            return
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
            for item in data:
                self._pairs.append(Pair(**item))
        except (json.JSONDecodeError, TypeError):
            self._pairs.clear()

    def _save(self) -> None:
        if self._path is None:
            return
        self._path.parent.mkdir(parents=True, exist_ok=True)
        payload = [asdict(pair) for pair in self._pairs]
        self._path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def add(self, pair: Pair) -> None:
        self._pairs.append(pair)
        self._save()

    def recent(self, n: int | None = None) -> list[Pair]:
        items = list(self._pairs)
        if n is None:
            return items
        return items[-n:] if n > 0 else []

    def last_direction(self) -> tuple[str, str] | None:
        if not self._pairs:
            return None
        last = self._pairs[-1]
        return last.src_lang, last.tgt_lang

    def clear(self) -> None:
        self._pairs.clear()
        self._save()

import time
from typing import Iterator

import ollama

from app.config import settings
from app.core.base_engine import BaseEngine


def _make_client() -> ollama.Client:
    return ollama.Client(host=settings.ollama_host)


def ollama_available() -> bool:
    try:
        _make_client().list()
        return True
    except Exception:
        return False


class LLMEngine(BaseEngine):
    name = "llm"
    estimated_ram_gb = 4.0

    def __init__(self, model: str | None = None) -> None:
        super().__init__()
        self.model = model or settings.llm_model
        self._client = _make_client()
        self.last_stats: dict[str, float] = {}

    def _options(self, temperature: float) -> dict:
        options: dict = {
            "num_ctx": settings.llm_num_ctx,
            "temperature": temperature,
        }
        if settings.llm_num_thread > 0:
            options["num_thread"] = settings.llm_num_thread
        return options

    def load(self) -> None:
        try:
            installed = {model.model for model in self._client.list().models}
        except Exception as exc:
            raise RuntimeError(
                "Ollama is not reachable. Start Ollama and retry."
            ) from exc
        if self.model not in installed and f"{self.model}:latest" not in installed:
            raise RuntimeError(
                f"Model '{self.model}' is not installed. "
                f"Run: ollama pull {self.model}"
            )
        self._client.generate(
            model=self.model,
            prompt="",
            keep_alive=settings.llm_keep_alive,
            options=self._options(0.0),
        )
        self._loaded = True

    def unload(self) -> None:
        try:
            self._client.generate(
                model=self.model,
                prompt="",
                keep_alive=0,
            )
        finally:
            self._loaded = False

    def chat_stream(
        self,
        messages: list[dict],
        temperature: float = 0.7,
    ) -> Iterator[str]:
        started = time.perf_counter()
        first_token_at: float | None = None
        stream = self._client.chat(
            model=self.model,
            messages=messages,
            stream=True,
            keep_alive=settings.llm_keep_alive,
            options=self._options(temperature),
        )
        for chunk in stream:
            text = chunk.message.content or ""
            if text:
                if first_token_at is None:
                    first_token_at = time.perf_counter() - started
                yield text
            if chunk.done:
                tokens = chunk.eval_count or 0
                seconds = (chunk.eval_duration or 0) / 1e9
                self.last_stats = {
                    "first_token_sec": first_token_at or 0.0,
                    "tokens": float(tokens),
                    "tokens_per_sec": (
                        tokens / seconds if seconds > 0 else 0.0
                    ),
                }

    def chat(
        self,
        messages: list[dict],
        temperature: float = 0.7,
    ) -> str:
        return "".join(self.chat_stream(messages, temperature))

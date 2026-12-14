import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from app.config import settings
from app.core.base_engine import BaseEngine

_LANGUAGES = {"auto": None, "en": "en", "ar": "ar", "arz": "ar"}
_LOGPROB_FLOOR = -1.0
_TARGET_PEAK = 0.7
_MAX_GAIN = 8.0
_QUIET_PEAK = 0.3
_MIN_PEAK = 0.002

ModelFactory = Callable[[str], Any]


@dataclass
class TranscriptionResult:
    text: str
    language: str
    language_probability: float
    audio_seconds: float
    seconds: float

    @property
    def realtime_factor(self) -> float:
        return self.seconds / self.audio_seconds if self.audio_seconds > 0 else 0.0


def normalize(audio: np.ndarray) -> np.ndarray:
    top = float(np.max(np.abs(audio))) if audio.size else 0.0
    if top < _MIN_PEAK or top >= _QUIET_PEAK:
        return audio
    gain = min(_TARGET_PEAK / top, _MAX_GAIN)
    return (audio * gain).astype(np.float32)


def _language_code(language: str) -> str | None:
    try:
        return _LANGUAGES[language]
    except KeyError:
        raise ValueError(
            f"Unsupported language '{language}'. Use one of: auto, en, ar, arz"
        ) from None


def _default_factory(path: str) -> Any:
    from faster_whisper import WhisperModel

    return WhisperModel(
        path,
        device="cpu",
        compute_type="int8",
        cpu_threads=settings.stt_threads,
    )


class SpeechToTextEngine(BaseEngine):
    name = "stt"
    estimated_ram_gb = settings.stt_ram_gb

    def __init__(
        self,
        model_dir: Path | None = None,
        model_factory: ModelFactory | None = None,
    ) -> None:
        super().__init__()
        self._dir = model_dir if model_dir is not None else settings.stt_model_dir
        self._factory = model_factory if model_factory is not None else _default_factory
        self._model: Any = None

    def load(self) -> None:
        if not (self._dir / "model.bin").exists():
            raise RuntimeError(
                "Speech model not found. Run: python -m scripts.download_stt_model"
            )
        self._model = self._factory(str(self._dir))
        self._loaded = True

    def unload(self) -> None:
        self._model = None
        self._loaded = False

    def transcribe(
        self,
        audio: np.ndarray,
        language: str | None = None,
    ) -> TranscriptionResult:
        if not self._loaded:
            raise RuntimeError("Speech engine is not loaded")
        code = _language_code(
            language if language is not None else settings.stt_language
        )
        samples = np.ascontiguousarray(audio, dtype=np.float32)
        duration = len(samples) / settings.audio_sample_rate
        if duration * 1000.0 < settings.stt_min_audio_ms:
            return TranscriptionResult("", code or "", 0.0, duration, 0.0)

        started = time.perf_counter()
        if settings.stt_normalize:
            samples = normalize(samples)
        segments, info = self._model.transcribe(
            samples,
            language=code,
            beam_size=settings.stt_beam_size,
            condition_on_previous_text=False,
            without_timestamps=True,
            vad_filter=False,
            no_speech_threshold=settings.stt_no_speech_threshold,
        )
        parts: list[str] = []
        for segment in segments:
            if (
                segment.no_speech_prob > settings.stt_no_speech_threshold
                and segment.avg_logprob < _LOGPROB_FLOOR
            ):
                continue
            text = segment.text.strip()
            if text:
                parts.append(text)
        return TranscriptionResult(
            text=" ".join(parts),
            language=info.language,
            language_probability=float(info.language_probability),
            audio_seconds=duration,
            seconds=time.perf_counter() - started,
        )

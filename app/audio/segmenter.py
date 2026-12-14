from collections import deque
from dataclasses import dataclass

import numpy as np

from app.config import settings


@dataclass
class SegmentEvent:
    kind: str
    audio: np.ndarray | None = None
    seconds: float = 0.0


class UtteranceSegmenter:
    def __init__(
        self,
        threshold: float,
        frame_ms: float,
        start_ms: float,
        end_silence_ms: float,
        preroll_ms: float,
        min_speech_ms: float,
        max_utterance_ms: float,
    ) -> None:
        self.threshold = threshold
        self._frame_seconds = frame_ms / 1000.0
        self._start_frames = max(1, round(start_ms / frame_ms))
        self._end_frames = max(1, round(end_silence_ms / frame_ms))
        self._preroll_frames = max(0, round(preroll_ms / frame_ms))
        self._min_voiced = max(1, round(min_speech_ms / frame_ms))
        self._max_frames = max(1, round(max_utterance_ms / frame_ms))
        self._idle: deque[np.ndarray] = deque(maxlen=self._preroll_frames + self._start_frames)
        self._buffer: list[np.ndarray] = []
        self._speaking = False
        self._speech_run = 0
        self._silence_run = 0
        self._voiced = 0

    @classmethod
    def from_settings(cls) -> "UtteranceSegmenter":
        return cls(
            threshold=settings.vad_threshold,
            frame_ms=settings.audio_frame_samples * 1000.0 / settings.audio_sample_rate,
            start_ms=settings.vad_start_ms,
            end_silence_ms=settings.vad_end_silence_ms,
            preroll_ms=settings.vad_preroll_ms,
            min_speech_ms=settings.vad_min_speech_ms,
            max_utterance_ms=settings.vad_max_utterance_ms,
        )

    @property
    def speaking(self) -> bool:
        return self._speaking

    def feed(self, frame: np.ndarray, probability: float) -> list[SegmentEvent]:
        voiced = probability >= self.threshold
        if self._speaking:
            return self._feed_speaking(frame, voiced)
        return self._feed_idle(frame, voiced)

    def flush(self) -> list[SegmentEvent]:
        if self._speaking:
            return [self._finish()]
        self._idle.clear()
        self._speech_run = 0
        return []

    def _feed_idle(self, frame: np.ndarray, voiced: bool) -> list[SegmentEvent]:
        self._idle.append(frame)
        if not voiced:
            self._speech_run = 0
            return []
        self._speech_run += 1
        if self._speech_run < self._start_frames:
            return []
        self._buffer = list(self._idle)
        self._idle.clear()
        self._speaking = True
        self._voiced = self._speech_run
        self._silence_run = 0
        return [SegmentEvent("start")]

    def _feed_speaking(self, frame: np.ndarray, voiced: bool) -> list[SegmentEvent]:
        self._buffer.append(frame)
        if voiced:
            self._voiced += 1
            self._silence_run = 0
        else:
            self._silence_run += 1
        if self._silence_run >= self._end_frames or len(self._buffer) >= self._max_frames:
            return [self._finish()]
        return []

    def _finish(self) -> SegmentEvent:
        frames, voiced = self._buffer, self._voiced
        self._buffer = []
        self._speaking = False
        self._speech_run = 0
        self._silence_run = 0
        self._voiced = 0
        self._idle.clear()
        seconds = len(frames) * self._frame_seconds
        if voiced < self._min_voiced:
            return SegmentEvent("discard", seconds=seconds)
        return SegmentEvent("end", np.concatenate(frames), seconds)

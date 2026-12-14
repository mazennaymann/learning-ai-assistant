import numpy as np
from silero_vad_lite import SileroVAD

from app.config import settings

_FRAME_SAMPLES = {16000: 512, 8000: 256}


class VoiceActivityDetector:
    def __init__(self, sample_rate: int | None = None) -> None:
        rate = sample_rate or settings.audio_sample_rate
        if rate not in _FRAME_SAMPLES:
            raise ValueError("VAD supports only 8000 or 16000 Hz")
        self.sample_rate = rate
        self.frame_samples = _FRAME_SAMPLES[rate]
        self._vad = SileroVAD(rate)

    def probability(self, frame: np.ndarray) -> float:
        if frame.shape != (self.frame_samples,):
            raise ValueError(f"Expected {self.frame_samples} samples, got shape {frame.shape}")
        data = np.ascontiguousarray(frame, dtype=np.float32)
        return float(self._vad.process(data.tobytes()))

    def reset(self) -> None:
        self._vad.reset()

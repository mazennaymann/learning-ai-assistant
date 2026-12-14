import queue

import numpy as np
import sounddevice as sd

from app.audio.devices import list_devices, resolve_device
from app.config import settings


class MicStream:
    def __init__(
        self,
        device: str | int | None = None,
        sample_rate: int | None = None,
        frame_samples: int | None = None,
        max_frames: int = 400,
    ) -> None:
        self.sample_rate = sample_rate or settings.audio_sample_rate
        self.frame_samples = frame_samples or settings.audio_frame_samples
        spec = device if device is not None else settings.audio_input_device
        self._device = resolve_device(spec, list_devices(), "input")
        self._queue: queue.Queue[np.ndarray] = queue.Queue(maxsize=max_frames)
        self._pending = np.empty(0, dtype=np.float32)
        self._stream: sd.InputStream | None = None
        self.dropped_frames = 0
        self.overflows = 0

    def _callback(self, indata, frames, time_info, status) -> None:
        if status.input_overflow:
            self.overflows += 1
        self._pending = np.concatenate((self._pending, indata[:, 0]))
        while len(self._pending) >= self.frame_samples:
            frame = self._pending[: self.frame_samples].copy()
            self._pending = self._pending[self.frame_samples:]
            try:
                self._queue.put_nowait(frame)
            except queue.Full:
                self.dropped_frames += 1

    def start(self) -> None:
        if self._stream is not None:
            return
        try:
            self._stream = sd.InputStream(
                samplerate=self.sample_rate,
                channels=1,
                dtype="float32",
                blocksize=self.frame_samples,
                device=self._device,
                callback=self._callback,
            )
            self._stream.start()
        except sd.PortAudioError as exc:
            self._stream = None
            raise RuntimeError(
                f"Could not open the microphone at {self.sample_rate} Hz: {exc}. "
                "Run: python -m scripts.audio_check devices"
            ) from exc

    def stop(self) -> None:
        if self._stream is None:
            return
        self._stream.stop()
        self._stream.close()
        self._stream = None

    def read(self, timeout: float = 1.0) -> np.ndarray:
        return self._queue.get(timeout=timeout)

    def clear(self) -> None:
        while True:
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break
        self._pending = np.empty(0, dtype=np.float32)

    def __enter__(self) -> "MicStream":
        self.start()
        return self

    def __exit__(self, *exc_info) -> None:
        self.stop()

import numpy as np
import sounddevice as sd

from app.audio.devices import list_devices, resolve_device
from app.config import settings


def make_tone(frequency: float, seconds: float, sample_rate: int = 16000, amplitude: float = 0.3) -> np.ndarray:
    count = int(seconds * sample_rate)
    t = np.arange(count, dtype=np.float32) / sample_rate
    tone = (amplitude * np.sin(2.0 * np.pi * frequency * t)).astype(np.float32)
    fade = min(count // 2, int(0.01 * sample_rate))
    if fade > 0:
        ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)
        tone[:fade] *= ramp
        tone[-fade:] *= ramp[::-1]
    return tone


class Player:
    def __init__(self, device: str | int | None = None) -> None:
        spec = device if device is not None else settings.audio_output_device
        self._device = resolve_device(spec, list_devices(), "output")

    def play(self, samples: np.ndarray, sample_rate: int, blocking: bool = True) -> None:
        try:
            sd.play(samples.astype(np.float32), samplerate=sample_rate, device=self._device, blocking=blocking)
        except sd.PortAudioError as exc:
            raise RuntimeError(
                f"Could not play audio: {exc}. Run: python -m scripts.audio_check devices"
            ) from exc

    def wait(self) -> None:
        sd.wait()

    def stop(self) -> None:
        sd.stop()

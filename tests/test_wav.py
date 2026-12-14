import wave

import numpy as np
import pytest

from app.audio.wav import load_wav, save_wav


def test_roundtrip(tmp_path):
    samples = (np.sin(np.linspace(0, 20, 1600)) * 0.5).astype(np.float32)
    path = tmp_path / "nested" / "tone.wav"
    save_wav(path, samples, 16000)
    loaded, rate = load_wav(path)
    assert rate == 16000
    assert loaded.shape == samples.shape
    assert np.allclose(loaded, samples, atol=1e-3)


def test_clipping_and_rejects_non_16bit(tmp_path):
    loud = tmp_path / "loud.wav"
    save_wav(loud, np.array([2.0, -2.0], dtype=np.float32), 8000)
    loaded, _ = load_wav(loud)
    assert loaded.max() <= 1.0
    assert loaded.min() >= -1.0

    bad = tmp_path / "bad.wav"
    with wave.open(str(bad), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(1)
        handle.setframerate(8000)
        handle.writeframes(b"\x80\x80")
    with pytest.raises(ValueError):
        load_wav(bad)

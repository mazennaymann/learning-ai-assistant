import numpy as np
import pytest

from app.audio.vad import VoiceActivityDetector


def test_silence_has_low_probability():
    vad = VoiceActivityDetector()
    probability = vad.probability(np.zeros(512, dtype=np.float32))
    assert 0.0 <= probability < 0.3


def test_reset_makes_processing_deterministic():
    rng = np.random.default_rng(0)
    frames = [rng.normal(0.0, 0.1, 512).astype(np.float32) for _ in range(6)]
    vad = VoiceActivityDetector()
    first = [vad.probability(f) for f in frames]
    vad.reset()
    second = [vad.probability(f) for f in frames]
    assert second == pytest.approx(first)
    assert all(0.0 <= p <= 1.0 for p in first)


def test_wrong_frame_size_and_rate_rejected():
    vad = VoiceActivityDetector()
    with pytest.raises(ValueError):
        vad.probability(np.zeros(100, dtype=np.float32))
    with pytest.raises(ValueError):
        VoiceActivityDetector(sample_rate=44100)

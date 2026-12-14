import numpy as np

from app.audio.player import make_tone


def test_make_tone_length_amplitude_and_fade():
    tone = make_tone(440.0, 0.5, 16000, 0.3)
    assert tone.shape == (8000,)
    assert tone.dtype == np.float32
    assert float(np.max(np.abs(tone))) <= 0.3 + 1e-6
    assert abs(tone[0]) < 1e-3
    assert abs(tone[-1]) < 0.05

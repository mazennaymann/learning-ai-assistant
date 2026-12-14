import numpy as np
import pytest

from app.audio.levels import meter, peak, rms, to_db


def test_silence_levels():
    silence = np.zeros(512, dtype=np.float32)
    assert rms(silence) == 0.0
    assert peak(silence) == 0.0
    assert to_db(rms(silence)) == -90.0


def test_full_scale_levels_and_meter():
    wave = np.tile(np.array([1.0, -1.0], dtype=np.float32), 256)
    assert rms(wave) == pytest.approx(1.0)
    assert peak(wave) == 1.0
    assert to_db(rms(wave)) == pytest.approx(0.0)
    assert meter(0.0, 10) == "#" * 10
    assert meter(-90.0, 10) == "-" * 10

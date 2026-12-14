import pytest

from app.audio.devices import AudioDevice, resolve_device

DEVICES = [
    AudioDevice(0, "Microphone Array (Realtek)", "MME", 2, 0, 44100.0),
    AudioDevice(1, "Speakers (Realtek)", "MME", 0, 2, 44100.0),
    AudioDevice(2, "USB Headset", "MME", 1, 2, 48000.0),
]


def test_resolve_none_returns_none():
    assert resolve_device(None, DEVICES, "input") is None
    assert resolve_device("", DEVICES, "output") is None


def test_resolve_index_and_name():
    assert resolve_device("2", DEVICES, "input") == 2
    assert resolve_device(1, DEVICES, "output") == 1
    assert resolve_device("headset", DEVICES, "output") == 2
    assert resolve_device("realtek", DEVICES, "input") == 0


def test_resolve_rejects_wrong_kind_or_unknown():
    with pytest.raises(ValueError):
        resolve_device("1", DEVICES, "input")
    with pytest.raises(ValueError):
        resolve_device("bluetooth", DEVICES, "output")
    with pytest.raises(ValueError):
        resolve_device("x", DEVICES, "both")

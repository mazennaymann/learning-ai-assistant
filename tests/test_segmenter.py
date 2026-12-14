import numpy as np

from app.audio.segmenter import SegmentEvent, UtteranceSegmenter


def make(**overrides) -> UtteranceSegmenter:
    params = dict(
        threshold=0.5,
        frame_ms=32.0,
        start_ms=96,
        end_silence_ms=640,
        preroll_ms=320,
        min_speech_ms=256,
        max_utterance_ms=30000,
    )
    params.update(overrides)
    return UtteranceSegmenter(**params)


def frame(index: int) -> np.ndarray:
    return np.full(512, index, dtype=np.float32)


def run(segmenter: UtteranceSegmenter, pattern: str) -> list[SegmentEvent]:
    events: list[SegmentEvent] = []
    for index, char in enumerate(pattern):
        events += segmenter.feed(frame(index), 1.0 if char == "S" else 0.0)
    return events


def kinds(events: list[SegmentEvent]) -> list[str]:
    return [e.kind for e in events]


def test_ignores_silence():
    assert run(make(), "." * 100) == []


def test_start_end_with_preroll():
    events = run(make(), "." * 15 + "S" * 10 + "." * 30)
    assert kinds(events) == ["start", "end"]
    audio = events[1].audio
    assert audio.shape == (40 * 512,)
    assert audio[0] == 5.0
    assert audio[-1] == 44.0
    assert abs(events[1].seconds - 40 * 0.032) < 1e-9


def test_blip_is_discarded():
    events = run(make(), "." * 5 + "S" * 3 + "." * 30)
    assert kinds(events) == ["start", "discard"]


def test_short_noise_is_ignored():
    assert run(make(), "." * 5 + "SS" + "." * 40 + "SS" + "." * 40) == []


def test_pause_does_not_split_utterance():
    events = run(make(), "S" * 10 + "." * 10 + "S" * 10 + "." * 30)
    assert kinds(events) == ["start", "end"]
    assert events[1].audio.shape == (50 * 512,)


def test_max_length_forces_end():
    events = run(make(max_utterance_ms=640), "S" * 30)
    assert kinds(events)[:2] == ["start", "end"]
    assert events[1].audio.shape == (20 * 512,)


def test_flush_returns_pending_utterance():
    segmenter = make()
    assert kinds(run(segmenter, "S" * 12)) == ["start"]
    flushed = segmenter.flush()
    assert kinds(flushed) == ["end"]
    assert flushed[0].audio.shape == (12 * 512,)
    assert segmenter.flush() == []

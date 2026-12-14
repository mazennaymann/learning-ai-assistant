from types import SimpleNamespace

import numpy as np
import pytest

from app.config import settings
from app.core.model_manager import ModelManager
from app.core.stt_engine import SpeechToTextEngine, normalize


real_model = pytest.mark.skipif(
    not (settings.stt_model_dir / "model.bin").exists(),
    reason="Speech model is not downloaded",
)


class FakeModel:
    def __init__(self, segments, language="en", probability=0.9):
        self.segments = segments
        self.info = SimpleNamespace(
            language=language,
            language_probability=probability,
        )
        self.calls = []

    def transcribe(self, audio, **kwargs):
        self.calls.append((audio, kwargs))
        return iter(self.segments), self.info


def segment(text, no_speech=0.01, logprob=-0.2):
    return SimpleNamespace(
        text=text,
        no_speech_prob=no_speech,
        avg_logprob=logprob,
    )


def speech(seconds=1.0):
    return np.full(
        int(16000 * seconds),
        0.1,
        dtype=np.float32,
    )


def make_engine(tmp_path, model):
    (tmp_path / "model.bin").write_bytes(b"x")
    engine = SpeechToTextEngine(
        model_dir=tmp_path,
        model_factory=lambda path: model,
    )
    engine.load()
    return engine


def test_normalize_scales_quiet_audio_with_cap():
    quiet = np.full(100, 0.1, dtype=np.float32)
    assert float(np.max(np.abs(normalize(quiet)))) == pytest.approx(0.7)
    very_quiet = np.full(100, 0.02, dtype=np.float32)
    assert float(np.max(np.abs(normalize(very_quiet)))) == pytest.approx(0.16)


def test_normalize_leaves_silence_empty_and_loud_audio():
    silence = np.zeros(100, dtype=np.float32)
    loud = np.full(100, 0.5, dtype=np.float32)
    assert np.array_equal(normalize(silence), silence)
    assert np.array_equal(normalize(loud), loud)
    assert normalize(np.empty(0, dtype=np.float32)).size == 0


def test_transcribe_joins_segments_and_reports_language(tmp_path):
    model = FakeModel([segment(" Hello"), segment(" world ")])
    engine = make_engine(tmp_path, model)
    result = engine.transcribe(speech())
    assert result.text == "Hello world"
    assert result.language == "en"
    assert result.audio_seconds == pytest.approx(1.0)


def test_drops_hallucinated_segments(tmp_path):
    model = FakeModel(
        [
            segment("Thank you.", no_speech=0.9, logprob=-1.5),
            segment("Real text"),
        ]
    )
    engine = make_engine(tmp_path, model)
    assert engine.transcribe(speech()).text == "Real text"


def test_too_short_audio_skips_model(tmp_path):
    model = FakeModel([segment("never used")])
    engine = make_engine(tmp_path, model)
    result = engine.transcribe(speech(0.1))
    assert result.text == ""
    assert model.calls == []


def test_language_mapping_and_options(tmp_path):
    model = FakeModel([segment("x")])
    engine = make_engine(tmp_path, model)
    engine.transcribe(speech(), "arz")
    engine.transcribe(speech(), "auto")
    engine.transcribe(speech(), "en")
    assert [call[1]["language"] for call in model.calls] == ["ar", None, "en"]
    assert model.calls[0][1]["vad_filter"] is False
    with pytest.raises(ValueError):
        engine.transcribe(speech(), "fr")


def test_requires_loaded_engine(tmp_path):
    engine = SpeechToTextEngine(
        model_dir=tmp_path,
        model_factory=lambda path: FakeModel([]),
    )
    with pytest.raises(RuntimeError):
        engine.transcribe(speech())


def test_load_fails_without_model_files(tmp_path):
    engine = SpeechToTextEngine(model_dir=tmp_path / "missing")
    with pytest.raises(RuntimeError, match="download_stt_model"):
        engine.load()


def test_unload_releases_model(tmp_path):
    engine = make_engine(tmp_path, FakeModel([segment("x")]))
    engine.unload()
    assert not engine.is_loaded
    with pytest.raises(RuntimeError):
        engine.transcribe(speech())


@real_model
def test_real_model_runs_on_silence():
    engine = SpeechToTextEngine()
    engine.load()
    try:
        result = engine.transcribe(
            np.zeros(16000, dtype=np.float32)
        )
        assert result.audio_seconds == pytest.approx(1.0)
        assert isinstance(result.text, str)
    finally:
        engine.unload()


@real_model
def test_real_model_via_manager():
    manager = ModelManager()
    manager.register(SpeechToTextEngine())
    assert manager.loaded_names() == []
    manager.get("stt")
    assert manager.loaded_names() == ["stt"]
    manager.unload_all()
    assert manager.loaded_names() == []

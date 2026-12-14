import re

import pytest

from app.config import settings
from app.core.glossary import Glossary
from app.core.model_manager import ModelManager
from app.core.translation_context import TranslationContext
from app.core.translation_engine import TranslationEngine

pytestmark = pytest.mark.skipif(
    not (settings.translation_model_dir / "model.bin").exists(),
    reason="Translation model is not downloaded",
)

ARABIC = re.compile(r"[\u0600-\u06FF]")
LATIN = re.compile(r"[A-Za-z]")


@pytest.fixture(scope="module")
def engine(tmp_path_factory):
    glossary = Glossary(tmp_path_factory.mktemp("glossary") / "glossary.json")
    translator = TranslationEngine(glossary=glossary, context=TranslationContext(None))
    translator.load()
    yield translator
    translator.unload()


def test_english_to_arabic(engine):
    result = engine.translate("Good morning, how are you today?")
    assert (result.src, result.tgt) == ("en", "ar")
    assert ARABIC.search(result.text)


def test_arabic_to_english(engine):
    result = engine.translate("أين تقع المحطة؟")
    assert (result.src, result.tgt) == ("ar", "en")
    assert LATIN.search(result.text)
    assert not ARABIC.search(result.text)
    assert "station" in result.text.lower()


def test_egyptian_target(engine):
    result = engine.translate("I want to go home now.", dialect=True)
    assert result.tgt == "arz"
    assert ARABIC.search(result.text)


def test_glossary_applied(engine):
    engine.glossary.add(en="deadline", ar="ميعاد التسليم")
    result = engine.translate("The deadline is tomorrow.")
    assert "ميعاد التسليم" in result.text
    assert "الموعد النهائي" not in result.text
    assert result.glossary_hits >= 1
    assert result.glossary_fallbacks == 0


def test_multiline_preserved(engine):
    result = engine.translate("Hello.\n\nThank you very much.")
    lines = result.text.split("\n")
    assert len(lines) == 3
    assert lines[1] == ""


def test_manager_lazy_load_and_unload():
    manager = ModelManager()
    manager.register(TranslationEngine(context=TranslationContext(None)))
    assert manager.loaded_names() == []
    manager.get("translation")
    assert manager.loaded_names() == ["translation"]
    manager.unload_all()
    assert manager.loaded_names() == []

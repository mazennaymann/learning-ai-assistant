import re

import pytest

from app.core.llm_engine import LLMEngine, ollama_available


pytestmark = pytest.mark.skipif(
    not ollama_available(),
    reason="Ollama is not running",
)


@pytest.fixture(scope="module")
def engine():
    llm = LLMEngine()
    try:
        llm.load()
    except RuntimeError as exc:
        pytest.skip(str(exc))
    yield llm
    llm.unload()


def test_english_reply(engine):
    reply = engine.chat(
        [{"role": "user", "content": "Reply with the single word: pong"}],
        temperature=0.0,
    )
    assert "pong" in reply.lower()


def test_arabic_reply(engine):
    reply = engine.chat(
        [{"role": "user", "content": "قل مرحباً بالعربية في جملة قصيرة"}],
        temperature=0.0,
    )
    assert re.search(r"[\u0600-\u06FF]", reply)


def test_stats_recorded(engine):
    engine.chat(
        [{"role": "user", "content": "Say hi"}],
        temperature=0.0,
    )
    assert engine.last_stats["tokens_per_sec"] > 0

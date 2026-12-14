import re

import pytest

from app.core.llm_engine import LLMEngine, ollama_available
from app.core.memory import ConversationMemory
from app.core.model_manager import ModelManager
from app.core.text_assistant import TextAssistant

pytestmark = pytest.mark.skipif(not ollama_available(), reason="Ollama is not running")

ARABIC = re.compile(r"[\u0600-\u06FF]")


@pytest.fixture(scope="module")
def assistant():
    manager = ModelManager()
    manager.register(LLMEngine())
    yield TextAssistant(manager, ConversationMemory())
    manager.unload_all()


def test_arabic_reply_when_requested(assistant):
    assistant.set_reply_lang("ar")
    reply = assistant.chat("Say hello and ask how I am.", session="t1")
    assert ARABIC.search(reply)


def test_remembers_name_in_session(assistant):
    assistant.set_reply_lang("en")
    assistant.chat("My name is Sara. Just say OK.", session="t2")
    reply = assistant.chat("What is my name?", session="t2")
    assert "sara" in reply.lower()


def test_correct_returns_text(assistant):
    assert assistant.correct("She go to school yesterday.").strip()

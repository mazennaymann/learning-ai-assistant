import pytest

from app.core import prompts
from app.core.base_engine import BaseEngine
from app.core.memory import ConversationMemory
from app.core.model_manager import ModelManager
from app.core.text_assistant import TextAssistant
from app.core.translation_engine import TranslationResult


class FakeLLM(BaseEngine):
    name = "llm"
    estimated_ram_gb = 0.5

    def __init__(self, reply: str = "OK") -> None:
        super().__init__()
        self.reply = reply
        self.calls: list[list[dict]] = []

    def load(self) -> None:
        self._loaded = True

    def unload(self) -> None:
        self._loaded = False

    def chat_stream(self, messages, temperature=0.7):
        self.calls.append(messages)
        words = self.reply.split(" ")
        for index, word in enumerate(words):
            yield word + (" " if index < len(words) - 1 else "")

    def chat(self, messages, temperature=0.7):
        return "".join(self.chat_stream(messages, temperature))


class FakeTranslator(BaseEngine):
    name = "translation"
    estimated_ram_gb = 1.0

    def __init__(self) -> None:
        super().__init__()
        self.calls: list[tuple] = []

    def load(self) -> None:
        self._loaded = True

    def unload(self) -> None:
        self._loaded = False

    def translate(self, text, src=None, tgt=None, dialect=False):
        self.calls.append((text, src, tgt, dialect))
        return TranslationResult(f"T:{text}", "en", "ar", 0, 0, 0.0)


def make(reply: str = "OK"):
    manager = ModelManager()
    llm = FakeLLM(reply)
    translator = FakeTranslator()
    manager.register(llm)
    manager.register(translator)
    return TextAssistant(manager, ConversationMemory()), llm, translator


def test_chat_stores_both_messages():
    assistant, _, _ = make("Hello there")
    assert assistant.chat("Hi") == "Hello there"
    history = assistant.memory.history("default")
    assert [m["role"] for m in history] == ["user", "assistant"]
    assert history[1]["content"] == "Hello there"


def test_second_turn_includes_history():
    assistant, llm, _ = make("OK")
    assistant.chat("My name is Sara")
    assistant.chat("What is my name?")
    sent = llm.calls[1]
    assert sent[0]["role"] == "system"
    assert [m["content"] for m in sent[1:]] == ["My name is Sara", "OK", "What is my name?"]


def test_auto_language_follows_user():
    assistant, llm, _ = make()
    assistant.chat("مرحبا كيف حالك")
    assert prompts.language_rule("ar") in llm.calls[0][0]["content"]
    assistant.chat("How are you?")
    assert prompts.language_rule("en") in llm.calls[1][0]["content"]


def test_reply_lang_override():
    assistant, llm, _ = make()
    assistant.set_reply_lang("en")
    assistant.chat("مرحبا")
    system = llm.calls[0][0]["content"]
    assert prompts.language_rule("en") in system
    assert prompts.language_rule("ar") not in system


def test_invalid_reply_lang_raises():
    assistant, _, _ = make()
    with pytest.raises(ValueError):
        assistant.set_reply_lang("fr")


def test_tasks_are_stateless():
    assistant, llm, _ = make("OK")
    assistant.chat("Hi")
    llm.reply = "Corrected: x"
    assert assistant.correct("I has a apple") == "Corrected: x"
    messages = llm.calls[-1]
    assert messages[0]["role"] == "system"
    assert "I has a apple" in messages[-1]["content"]
    assert all(m["content"] not in {"Hi", "OK"} for m in messages)
    assert len(assistant.memory.history("default")) == 2


def test_rephrase_invalid_style_raises_before_calling_llm():
    assistant, llm, _ = make()
    with pytest.raises(ValueError):
        assistant.rephrase("hello", "pirate")
    assert llm.calls == []


def test_partial_reply_saved_when_stream_closed():
    assistant, _, _ = make("one two three")
    stream = assistant.chat_stream("Hi")
    assert next(stream) == "one "
    stream.close()
    history = assistant.memory.history("default")
    assert history[-1] == {"role": "assistant", "content": "one"}


def test_compaction_after_long_chat():
    reply = ("word " * 120).strip()
    question = ("q " * 300).strip()
    assistant, _, _ = make(reply)
    for _ in range(4):
        assistant.chat(question)
    assert assistant.memory.summary("default") != ""
    assert len(assistant.memory.history("default")) == 6


def test_translate_delegates_to_engine():
    assistant, _, translator = make()
    result = assistant.translate("Hello", tgt="arz")
    assert result.text == "T:Hello"
    assert translator.calls == [("Hello", None, "arz", False)]

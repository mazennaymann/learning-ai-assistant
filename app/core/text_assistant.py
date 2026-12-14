from typing import Iterator

from app.config import settings
from app.core import prompts
from app.core.memory import ConversationMemory
from app.core.model_manager import ModelManager
from app.core.text_utils import detect_language
from app.core.translation_engine import TranslationResult

DEFAULT_SESSION = "default"
REPLY_LANGS = {"auto", "en", "ar", "arz"}
MAX_SUMMARY_CHARS = 1200


def _clean(text: str) -> str:
    text = text.strip()
    if not text:
        raise ValueError("Empty text")
    return text


class TextAssistant:
    def __init__(self, manager: ModelManager, memory: ConversationMemory | None = None) -> None:
        self._manager = manager
        self.memory = memory if memory is not None else ConversationMemory(settings.chat_db_path)
        self.reply_lang = "auto"
        self._last_lang = "en"

    def set_reply_lang(self, lang: str) -> None:
        if lang not in REPLY_LANGS:
            raise ValueError(f"Unsupported reply language '{lang}'. Use one of: auto, en, ar, arz")
        self.reply_lang = lang

    def _chat_lang(self, text: str) -> str:
        if self.reply_lang != "auto":
            return self.reply_lang
        detected = detect_language(text)
        if detected:
            self._last_lang = detected
        return self._last_lang

    def _task_lang(self) -> str:
        return "ar" if self.reply_lang == "auto" else self.reply_lang

    def chat_stream(self, text: str, session: str = DEFAULT_SESSION) -> Iterator[str]:
        text = _clean(text)
        llm = self._manager.get("llm")
        lang = self._chat_lang(text)
        self.memory.add(session, "user", text)
        messages = [{"role": "system", "content": prompts.chat_system(lang, self.memory.summary(session))}]
        messages += self.memory.window(session, settings.chat_history_chars)

        parts: list[str] = []
        completed = False
        try:
            for chunk in llm.chat_stream(messages, temperature=settings.chat_temperature):
                parts.append(chunk)
                yield chunk
            completed = True
        finally:
            reply = "".join(parts).strip()
            if reply:
                self.memory.add(session, "assistant", reply)
                if completed:
                    self._compact(llm, session)

    def chat(self, text: str, session: str = DEFAULT_SESSION) -> str:
        return "".join(self.chat_stream(text, session))

    def _compact(self, llm, session: str) -> None:
        if self.memory.total_chars(session) <= settings.chat_history_chars:
            return

        def summarizer(previous: str, old: list[dict]) -> str:
            reply = llm.chat(prompts.summary_messages(previous, old), temperature=settings.task_temperature)
            return reply.strip()[:MAX_SUMMARY_CHARS]

        self.memory.compact(session, settings.chat_keep_last, summarizer)

    def _task(self, messages: list[dict]) -> str:
        llm = self._manager.get("llm")
        return llm.chat(messages, temperature=settings.task_temperature).strip()

    def explain(self, text: str) -> str:
        return self._task(prompts.explain_messages(_clean(text), self._task_lang()))

    def correct(self, text: str) -> str:
        return self._task(prompts.correct_messages(_clean(text), self._task_lang()))

    def rephrase(self, text: str, style: str = "formal") -> str:
        return self._task(prompts.rephrase_messages(_clean(text), style))

    def translate(
        self, text: str, src: str | None = None, tgt: str | None = None, dialect: bool = False
    ) -> TranslationResult:
        engine = self._manager.get("translation")
        return engine.translate(_clean(text), src=src, tgt=tgt, dialect=dialect)

    def reset(self, session: str = DEFAULT_SESSION) -> None:
        self.memory.clear(session)

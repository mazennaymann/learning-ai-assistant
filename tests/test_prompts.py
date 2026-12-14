import pytest

from app.core import prompts


def assert_valid(messages: list[dict], text: str) -> None:
    assert messages[0]["role"] == "system"
    assert messages[-1]["role"] == "user"
    assert text in messages[-1]["content"]
    roles = [m["role"] for m in messages[1:]]
    assert roles == ["user", "assistant"] * ((len(roles) - 1) // 2) + ["user"]


def test_language_rules():
    assert "Egyptian" in prompts.language_rule("arz")
    assert "Arabic" in prompts.language_rule("ar")
    assert "English" in prompts.language_rule("en")
    with pytest.raises(ValueError):
        prompts.language_rule("fr")


def test_chat_system_includes_summary_only_when_present():
    assert "Summary" not in prompts.chat_system("en")
    assert "likes tea" in prompts.chat_system("en", "User likes tea")


def test_task_messages_shape():
    assert_valid(prompts.explain_messages("run out of", "ar"), "run out of")
    assert_valid(prompts.correct_messages("I has", "ar"), "I has")
    assert_valid(prompts.rephrase_messages("hello", "casual"), "hello")
    assert "Write the explanations in Arabic." in prompts.explain_messages("x", "ar")[0]["content"]


def test_rephrase_unknown_style_raises():
    with pytest.raises(ValueError):
        prompts.rephrase_messages("hi", "pirate")


def test_every_language_and_style_has_examples():
    for lang in prompts.LANG_NAMES:
        assert len(prompts.explain_messages("x", lang)) > 2
        assert len(prompts.correct_messages("x", lang)) > 2
    for style in prompts.STYLES:
        assert len(prompts.rephrase_messages("x", style)) > 2


def test_input_is_wrapped_in_text_tags():
    wrapped = "<text>\nhello world\n</text>"
    assert prompts.explain_messages("hello world", "en")[-1]["content"] == wrapped
    assert prompts.correct_messages("hello world", "arz")[-1]["content"] == wrapped
    assert prompts.rephrase_messages("hello world", "short")[-1]["content"] == wrapped

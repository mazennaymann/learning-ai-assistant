from app.core.text_utils import detect_language, split_lines, split_sentences


def test_detect_english():
    assert detect_language("Hello, how are you?") == "en"


def test_detect_arabic():
    assert detect_language("مرحبا كيف حالك") == "ar"


def test_detect_none_for_digits():
    assert detect_language("123 !!!") is None


def test_split_sentences_and_lines():
    assert split_sentences(
        "Hello there. How are you? Fine!"
    ) == ["Hello there.", "How are you?", "Fine!"]
    assert split_lines("One.\n\nTwo. Three.") == [
        ["One."],
        [],
        ["Two.", "Three."],
    ]

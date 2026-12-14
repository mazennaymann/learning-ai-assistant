import re


_ARABIC = re.compile(r"[\u0600-\u06FF]")
_LATIN = re.compile(r"[A-Za-z]")
_SENTENCE_END = re.compile(r"(?<=[.!?؟…])\s+")


def detect_language(text: str) -> str | None:
    arabic = len(_ARABIC.findall(text))
    latin = len(_LATIN.findall(text))
    if arabic == 0 and latin == 0:
        return None
    return "ar" if arabic > latin else "en"


def _chunk_words(sentence: str, max_words: int) -> list[str]:
    words = sentence.split()
    if len(words) <= max_words:
        return [sentence]
    return [
        " ".join(words[i:i + max_words])
        for i in range(0, len(words), max_words)
    ]


def split_sentences(text: str, max_words: int = 60) -> list[str]:
    parts = [p.strip() for p in _SENTENCE_END.split(text) if p.strip()]
    result: list[str] = []
    for part in parts:
        result.extend(_chunk_words(part, max_words))
    return result


def split_lines(text: str) -> list[list[str]]:
    return [split_sentences(line) for line in text.split("\n")]

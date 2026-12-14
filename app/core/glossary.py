import json
import re
from dataclasses import dataclass
from pathlib import Path

_LANGS = {"en", "ar", "arz"}
_ARABIC_RANGE = "\u0600-\u06FF"
_DIACRITICS = "\u064B-\u0652"


@dataclass(frozen=True)
class Dummy:
    en: str
    ar: str
    en_pattern: str
    ar_pattern: str


@dataclass(frozen=True)
class Slot:
    pattern: str
    term: str


DUMMIES = (
    Dummy("giraffe", "زرافة", r"giraffes?", r"زراف[ةه]"),
    Dummy("penguin", "بطريق", r"penguins?", r"بطريق"),
    Dummy("pineapple", "أناناس", r"pineapples?", r"[أا]ناناس"),
    Dummy("telescope", "تلسكوب", r"telescopes?", r"تي?ل[يى]?سكوب"),
    Dummy("volcano", "بركان", r"volcano(?:e?s)?", r"بركان"),
    Dummy("dinosaur", "ديناصور", r"dinosaurs?", r"دين[اى]?صور"),
    Dummy("octopus", "أخطبوط", r"octopus(?:es)?|octopi", r"[أا]خطبوط"),
    Dummy("dolphin", "دلفين", r"dolphins?", r"دو?لفين"),
    Dummy("parrot", "ببغاء", r"parrots?", r"ببغا(?:ء)?"),
)


def _restore_english(text: str, slot: Slot) -> tuple[str, bool]:
    regex = re.compile(rf"\b(?:(?P<art>an?)\s+)?(?:{slot.pattern})\b", re.IGNORECASE)
    found = False

    def replace(match: re.Match) -> str:
        nonlocal found
        found = True
        term = slot.term
        if match.group("art"):
            article = "an" if term[:1].lower() in "aeiou" else "a"
            result = f"{article} {term}"
        else:
            result = term
        if match.group(0)[:1].isupper():
            result = result[:1].upper() + result[1:]
        return result

    return regex.sub(replace, text), found


def _restore_arabic(text: str, slot: Slot) -> tuple[str, bool]:
    regex = re.compile(
        rf"(?<![{_ARABIC_RANGE}])(?P<pre>[وفبكل]{{0,2}})(?P<al>ال)?(?:{slot.pattern})"
        rf"[{_DIACRITICS}]*(?![{_ARABIC_RANGE}])"
    )
    found = False

    def replace(match: re.Match) -> str:
        nonlocal found
        found = True
        pre = match.group("pre")
        definite = bool(match.group("al"))
        term = slot.term
        if " " not in term.strip():
            stem = term[2:] if term.startswith("ال") and len(term) > 2 else term
            if pre.endswith("لل"):
                term = stem
            elif definite:
                term = "ال" + stem
            else:
                term = stem
        return pre + term

    return regex.sub(replace, text), found


class Glossary:
    def __init__(self, path: Path) -> None:
        self._path = path
        self._entries: list[dict[str, str]] = []
        self._load()

    def _load(self) -> None:
        if not self._path.exists():
            return
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return
        self._entries = [e for e in data.get("entries", []) if isinstance(e, dict)]

    def save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"entries": self._entries}
        self._path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def add(self, **terms: str) -> None:
        if not terms or not set(terms) <= _LANGS or len(terms) < 2:
            raise ValueError("Provide at least two of: en, ar, arz")
        self._entries.append(dict(terms))

    @staticmethod
    def _term(entry: dict[str, str], lang: str) -> str | None:
        value = entry.get(lang)
        if not value and lang == "arz":
            value = entry.get("ar")
        return value or None

    def pairs(self, src: str, tgt: str) -> list[tuple[str, str]]:
        result = []
        for entry in self._entries:
            source_term = self._term(entry, src)
            target_term = self._term(entry, tgt)
            if source_term and target_term:
                result.append((source_term, target_term))
        result.sort(key=lambda p: len(p[0]), reverse=True)
        return result

    def mask(self, text: str, src: str, tgt: str) -> tuple[str, list[Slot]]:
        lowered = text.lower()
        available = [d for d in DUMMIES if d.en not in lowered and d.ar not in text]
        slots: list[Slot] = []
        seen: set[str] = set()
        for source_term, target_term in self.pairs(src, tgt):
            key = source_term.lower()
            if key in seen:
                continue
            pattern = re.compile(rf"(?<!\w){re.escape(source_term)}(?!\w)", re.IGNORECASE)
            if not pattern.search(text):
                continue
            if not available:
                break
            dummy = available.pop(0)
            word = dummy.en if src == "en" else dummy.ar

            def replace(match: re.Match, word: str = word) -> str:
                if src == "en" and match.group(0)[:1].isupper():
                    return word.capitalize()
                return word

            text = pattern.sub(replace, text)
            seen.add(key)
            slots.append(Slot(dummy.en_pattern if tgt == "en" else dummy.ar_pattern, target_term))
        return text, slots

    @staticmethod
    def restore(text: str, slots: list[Slot], tgt: str) -> tuple[str, bool]:
        complete = True
        for slot in slots:
            if tgt == "en":
                text, found = _restore_english(text, slot)
            else:
                text, found = _restore_arabic(text, slot)
            complete = complete and found
        return text, complete

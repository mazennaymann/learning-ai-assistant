from app.core.translation_context import Pair, TranslationContext


def make_pair(i: int) -> Pair:
    return Pair("en", "ar", f"s{i}", f"t{i}")


def test_max_pairs():
    context = TranslationContext(None, max_pairs=3)
    for i in range(5):
        context.add(make_pair(i))
    assert [pair.source for pair in context.recent()] == ["s2", "s3", "s4"]


def test_persistence(tmp_path):
    path = tmp_path / "context.json"
    context = TranslationContext(path, max_pairs=5)
    context.add(make_pair(1))
    again = TranslationContext(path, max_pairs=5)
    assert again.recent()[0].target == "t1"


def test_last_direction():
    context = TranslationContext(None)
    assert context.last_direction() is None
    context.add(Pair("ar", "en", "a", "b"))
    assert context.last_direction() == ("ar", "en")

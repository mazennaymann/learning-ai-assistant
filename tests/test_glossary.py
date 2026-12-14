from app.core.glossary import Glossary


def make(tmp_path):
    glossary = Glossary(tmp_path / "glossary.json")
    glossary.add(en="kernel", ar="النواة")
    glossary.add(en="machine learning", ar="تعلم الآلة", arz="تعلم الالة")
    glossary.add(en="learning", ar="التعلم")
    glossary.add(en="deadline", ar="الموعد النهائي")
    return glossary


def test_mask_replaces_term_with_dummy_word(tmp_path):
    glossary = make(tmp_path)
    masked, slots = glossary.mask("The kernel is fast.", "en", "ar")
    assert masked == "The giraffe is fast."
    assert len(slots) == 1


def test_restore_arabic_definite_and_prefix(tmp_path):
    glossary = make(tmp_path)
    _, slots = glossary.mask("The kernel is fast.", "en", "ar")
    cases = [
        ("الزرافة سريعة", "النواة سريعة"),
        ("بالزرافة", "بالنواة"),
        ("للزرافة", "للنواة"),
        ("زرافة جديدة", "نواة جديدة"),
    ]
    for source, expected in cases:
        text, complete = glossary.restore(source, slots, "ar")
        assert complete
        assert text == expected
    _, complete = glossary.restore("لا شيء", slots, "ar")
    assert not complete


def test_restore_multiword_term_kept_as_is(tmp_path):
    glossary = make(tmp_path)
    _, slots = glossary.mask("The deadline is tomorrow.", "en", "ar")
    text, complete = glossary.restore("الزرافة غدا", slots, "ar")
    assert complete
    assert text == "الموعد النهائي غدا"


def test_restore_english_article_and_case(tmp_path):
    glossary = Glossary(tmp_path / "glossary.json")
    glossary.add(en="apple", ar="تفاحة")
    _, slots = glossary.mask("رأيت تفاحة", "ar", "en")
    text, complete = glossary.restore("I saw a giraffe.", slots, "en")
    assert complete
    assert text == "I saw an apple."
    text, _ = glossary.restore("Giraffe is tall.", slots, "en")
    assert text == "Apple is tall."


def test_case_insensitive_and_word_boundary(tmp_path):
    glossary = make(tmp_path)
    masked, slots = glossary.mask("KERNEL and kernels", "en", "ar")
    assert masked == "Giraffe and kernels"
    assert len(slots) == 1


def test_longest_term_wins(tmp_path):
    glossary = make(tmp_path)
    masked, slots = glossary.mask("I like machine learning.", "en", "ar")
    assert masked == "I like giraffe."
    assert len(slots) == 1


def test_arz_falls_back_to_ar(tmp_path):
    glossary = make(tmp_path)
    _, slots = glossary.mask("kernel", "en", "arz")
    assert [s.term for s in slots] == ["النواة"]


def test_save_and_reload(tmp_path):
    glossary = make(tmp_path)
    glossary.save()
    again = Glossary(tmp_path / "glossary.json")
    assert again.pairs("en", "ar") == glossary.pairs("en", "ar")

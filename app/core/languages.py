NLLB_CODES = {
    "en": "eng_Latn",
    "ar": "arb_Arab",
    "arz": "arz_Arab",
}


def nllb_code(lang: str) -> str:
    try:
        return NLLB_CODES[lang]
    except KeyError:
        raise ValueError(
            f"Unsupported language '{lang}'. Use one of: en, ar, arz"
        ) from None

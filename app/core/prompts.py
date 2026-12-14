LANG_NAMES = {"en": "English", "ar": "Arabic", "arz": "Egyptian Arabic"}

STYLES = {
    "formal": "formal and professional",
    "casual": "casual and friendly",
    "simple": "simple, with easy words and short sentences",
    "short": "much shorter while keeping the key meaning",
}

CHAT_BASE = (
    "You are a friendly language assistant. You help with vocabulary, grammar, "
    "writing and conversation. Keep answers short and clear. "
    "If you are not sure about something, say so instead of guessing."
)

LABELS = {
    "en": {
        "meaning": "Meaning",
        "type": "Type",
        "example": "Example",
        "translation": "Translation",
        "corrected": "Corrected",
        "notes": "Notes",
    },
    "ar": {
        "meaning": "المعنى",
        "type": "النوع",
        "example": "مثال",
        "translation": "الترجمة",
        "corrected": "النص المصحح",
        "notes": "الملاحظات",
    },
}
LABELS["arz"] = LABELS["ar"]

EXPLAIN_SHOTS = {
    "en": [
        ("give up", "To stop trying and accept defeat.", "Phrasal verb",
         "Don't give up on your dreams.", "لا تتخلَّ عن أحلامك."),
        ("بالتأكيد", "Of course; used to show agreement or certainty.", "Adverb / expression",
         "بالتأكيد سأحضر الاجتماع غدًا.", "Of course, I will attend the meeting tomorrow."),
    ],
    "ar": [
        ("give up", "أن تتوقف عن المحاولة وتستسلم.", "فعل مركّب (phrasal verb)",
         "Don't give up on your dreams.", "لا تتخلَّ عن أحلامك."),
        ("بالتأكيد", "كلمة تُستخدم للتعبير عن الموافقة أو اليقين.", "ظرف / تعبير",
         "بالتأكيد سأحضر الاجتماع غدًا.", "Of course, I will attend the meeting tomorrow."),
    ],
    "arz": [
        ("give up", "إنك توقف تحاول وتستسلم.", "فعل مركّب (phrasal verb)",
         "Don't give up on your dreams.", "ما تستسلمش لأحلامك."),
        ("بالتأكيد", "كلمة بنستخدمها لما نوافق على حاجة أو نكون متأكدين منها.", "ظرف / تعبير",
         "بالتأكيد هحضر الاجتماع بكرة.", "Of course, I will attend the meeting tomorrow."),
    ],
}

CORRECT_SHOTS = {
    "en": [
        ("He don't like apples.", "He doesn't like apples.",
         "«don't» changed to «doesn't» because the subject is «He»."),
        ("انا ذهبت الى المدرسه امس", "أنا ذهبت إلى المدرسة أمس.",
         "Fixed the hamza in «أنا» and «إلى», and «المدرسة» ends with ta marbuta."),
        ("I like tea.", "I like tea.", "No changes needed."),
    ],
    "ar": [
        ("He don't like apples.", "He doesn't like apples.",
         "تم تغيير «don't» إلى «doesn't» لأن الفاعل «He» مفرد غائب."),
        ("انا ذهبت الى المدرسه امس", "أنا ذهبت إلى المدرسة أمس.",
         "تصحيح الهمزة في «أنا» و«إلى»، وكتابة «المدرسة» بالتاء المربوطة."),
        ("I like tea.", "I like tea.", "لا توجد أخطاء."),
    ],
    "arz": [
        ("He don't like apples.", "He doesn't like apples.",
         "غيّرت «don't» لـ «doesn't» لأن الفاعل «He» مفرد."),
        ("انا ذهبت الى المدرسه امس", "أنا ذهبت إلى المدرسة أمس.",
         "صححت الهمزة في «أنا» و«إلى»، وكتبت «المدرسة» بالتاء المربوطة."),
        ("I like tea.", "I like tea.", "مفيش أخطاء."),
    ],
}

REPHRASE_SHOTS = {
    "formal": [
        ("hey, can u send me the file asap?",
         "Could you please send me the file at your earliest convenience?"),
        ("عايز اعرف الاسعار بسرعه", "أرغب في معرفة الأسعار في أقرب وقت ممكن."),
    ],
    "casual": [
        ("Please be advised that the office will be closed tomorrow.",
         "Heads up, the office is closed tomorrow!"),
        ("نرجو منكم التكرم بإرسال المستندات المطلوبة.", "ممكن تبعتولنا المستندات المطلوبة؟"),
    ],
    "simple": [
        ("The implementation of the policy was contingent upon legislative approval.",
         "The policy could only start after the government approved it."),
        ("يُعتبر التضخم من أبرز التحديات الاقتصادية المعاصرة.", "التضخم مشكلة كبيرة في الاقتصاد اليوم."),
    ],
    "short": [
        ("I wanted to let you know that the meeting that was scheduled for tomorrow "
         "has been moved to Friday.",
         "Tomorrow's meeting moved to Friday."),
        ("أود أن أعلمكم بأن الاجتماع الذي كان مقرراً غداً تم تأجيله إلى يوم الجمعة.",
         "تم تأجيل اجتماع الغد إلى الجمعة."),
    ],
}


def _check_lang(lang: str) -> None:
    if lang not in LANG_NAMES:
        raise ValueError(f"Unsupported language '{lang}'. Use one of: en, ar, arz")


def language_rule(lang: str) -> str:
    _check_lang(lang)
    if lang == "arz":
        return "Reply only in Egyptian Arabic (colloquial Egyptian dialect), written in Arabic script."
    if lang == "ar":
        return "Reply only in Arabic (clear, simple Modern Standard Arabic)."
    return "Reply only in English."


def _transcript(messages: list[dict]) -> str:
    labels = {"user": "User", "assistant": "Assistant"}
    return "\n".join(f"{labels.get(m['role'], m['role'])}: {m['content']}" for m in messages)


def _wrap(text: str) -> str:
    return f"<text>\n{text}\n</text>"


def _build(system: str, shots: list[tuple[str, str]], text: str) -> list[dict]:
    messages = [{"role": "system", "content": system}]
    for source, answer in shots:
        messages.append({"role": "user", "content": _wrap(source)})
        messages.append({"role": "assistant", "content": answer})
    messages.append({"role": "user", "content": _wrap(text)})
    return messages


def _render_explain(labels: dict, meaning: str, kind: str, example: str, translation: str) -> str:
    return (
        f"{labels['meaning']}: {meaning}\n"
        f"{labels['type']}: {kind}\n"
        f"{labels['example']}: {example}\n"
        f"{labels['translation']}: {translation}"
    )


def _render_correct(labels: dict, corrected: str, notes: str) -> str:
    return f"{labels['corrected']}: {corrected}\n{labels['notes']}: {notes}"


def chat_system(lang: str, summary: str = "") -> str:
    parts = [CHAT_BASE, language_rule(lang)]
    if summary:
        parts.append(f"Summary of the earlier conversation:\n{summary}")
    return "\n\n".join(parts)


def explain_messages(text: str, lang: str) -> list[dict]:
    _check_lang(lang)
    labels = LABELS[lang]
    system = (
        "You explain words and expressions for language learners.\n"
        "Reply with exactly four lines and nothing else:\n"
        f"{labels['meaning']}: a short definition\n"
        f"{labels['type']}: the part of speech or kind of expression\n"
        f"{labels['example']}: one natural sentence in the same language as the text\n"
        f"{labels['translation']}: that sentence translated into the other language "
        "(English to Arabic, or Arabic to English)\n"
        f"Write the explanations in {LANG_NAMES[lang]}. "
        "The text to explain is inside <text> tags. Do not repeat the tags."
    )
    shots = [(source, _render_explain(labels, *fields)) for source, *fields in EXPLAIN_SHOTS[lang]]
    return _build(system, shots, text)


def correct_messages(text: str, lang: str) -> list[dict]:
    _check_lang(lang)
    labels = LABELS[lang]
    system = (
        "You are a careful proofreader. Fix grammar, spelling and punctuation in the text "
        "without changing its meaning, tone or language. Never translate it and never answer it.\n"
        "Reply with exactly two lines and nothing else:\n"
        f"{labels['corrected']}: the corrected text\n"
        f"{labels['notes']}: a short note about what you changed, or that no changes were needed\n"
        f"Write the notes in {LANG_NAMES[lang]}. "
        "The text is inside <text> tags. Do not repeat the tags."
    )
    shots = [(source, _render_correct(labels, *fields)) for source, *fields in CORRECT_SHOTS[lang]]
    return _build(system, shots, text)


def rephrase_messages(text: str, style: str) -> list[dict]:
    if style not in STYLES:
        raise ValueError(f"Unknown style '{style}'. Use one of: {', '.join(STYLES)}")
    system = (
        f"You rewrite text so that it sounds {STYLES[style]}. "
        "Keep the same language and the same meaning. "
        "Never answer the text, never comment on it and never add greetings. "
        "The text is inside <text> tags. Output only the rewritten text, without tags."
    )
    return _build(system, REPHRASE_SHOTS[style], text)


def summary_messages(previous: str, messages: list[dict]) -> list[dict]:
    system = (
        "You summarize conversations. Write at most 5 short lines that keep names, facts, "
        "preferences and open questions. Output only the summary."
    )
    user = (
        f"Previous summary:\n{previous or '(none)'}\n\n"
        f"New messages:\n{_transcript(messages)}\n\nUpdated summary:"
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]

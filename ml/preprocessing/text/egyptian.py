"""Keep Egyptian wording and code-switches while normalizing surface forms."""

import unicodedata

DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
DIACRITICS = frozenset("\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652\u0670")
POLICIES = {"asr_train", "asr_eval", "tts", "nlu"}


def normalize(text, policy):
    if policy not in POLICIES:
        raise ValueError(f"Unknown normalization policy: {policy}")
    text = unicodedata.normalize("NFC", text).replace("ـ", "")
    if policy == "tts":
        return " ".join(text.split())
    text = "".join(character for character in text if character not in DIACRITICS).translate(DIGITS)
    if policy == "asr_eval":
        text = " ".join(token.strip('،؛؟,.!?"“”«»()[]') for token in text.casefold().split())
    return " ".join(text.split())


def detected_script(text):
    names = {unicodedata.name(c, "").split(" ", 1)[0] for c in text if c.isalpha()}
    arabic, latin = "ARABIC" in names, "LATIN" in names
    if arabic and latin:
        return "arabic_latin"
    if arabic:
        return "arabic"
    return "latin" if latin else "unknown"

import re
import unicodedata
from collections.abc import Iterable

APOSTROPHES = str.maketrans({"’": "'", "‘": "'", "ʼ": "'"})


def pronunciation_text(text: str) -> str:
    words = re.findall(r"[^\W_]+(?:['’‘ʼ\-‐‑][^\W_]+)*", unicodedata.normalize("NFC", text))
    return " ".join(words)


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFC", text).translate(APOSTROPHES)
    return " ".join(text.casefold().split()).rstrip(".!? ").strip()


def normalize_ipa(text: str) -> str:
    return "".join(unicodedata.normalize("NFC", text).replace("|", "").split())


def matches_answer(value: str, answers: Iterable[str], *, ipa: bool = False) -> bool:
    normalize = normalize_ipa if ipa else normalize_text
    normalized = normalize(value)
    return bool(normalized) and any(normalized == normalize(answer) for answer in answers)

"""Text normalisation shared by generation, answering and scoring."""

from __future__ import annotations

import re
import unicodedata

_TOKEN = re.compile(r"[a-z0-9]+(?:[.,][0-9]+)*")
_STOPWORDS = (
    "a an and are as at be by does do for from has have how in is it its of on or that the "
    "to was what which who whose with name according latest"
)
STOPWORDS = frozenset(_STOPWORDS.split())


def fold(text: str) -> str:
    """Lowercase and strip accents."""
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch)).lower()


def normalize(text: str) -> str:
    """Canonical form for exact-match comparison: folded, punctuation-free, single spaces."""
    text = fold(text)
    text = re.sub(r"(?<=\d),(?=\d)", "", text)  # 1,234 -> 1234
    text = re.sub(r"[^a-z0-9. ]+", " ", text)
    text = re.sub(r"(?<!\d)\.|\.(?!\d)", " ", text)  # keep decimal points only
    return " ".join(text.split())


def tokenize(text: str) -> list[str]:
    """Lowercased alphanumeric tokens; numbers keep their separators (``1,234.5``)."""
    return _TOKEN.findall(fold(text))


def content_tokens(text: str) -> list[str]:
    return [t for t in tokenize(text) if t not in STOPWORDS]


def contains_phrase(haystack: str, needle: str) -> bool:
    """Case- and accent-insensitive whole-phrase containment."""
    if not needle.strip():
        return False
    pattern = r"(?<![\w])" + re.escape(fold(needle).strip()) + r"(?![\w])"
    return re.search(pattern, fold(haystack)) is not None

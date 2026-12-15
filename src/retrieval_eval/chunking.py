"""Chunking strategies that record exact character offsets.

A "word" is a maximal run of non-whitespace characters. Every strategy returns
chunks whose ``text`` equals ``document.text[start:end]``, in document order,
covering every non-whitespace character at least once.
"""

from __future__ import annotations

import bisect
import itertools
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass

from retrieval_eval.schema import Chunk, Document

_WORD = re.compile(r"\S+")
_HEADING = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t]*$", re.MULTILINE)
# Sentence boundary: end punctuation, whitespace, then something that can start a sentence.
_SENT_BOUNDARY = re.compile(r"(?<=[.!?])[ \t]+(?=[\"'(\[]?[A-Z0-9])")

Span = tuple[int, int]


def word_spans(text: str, start: int = 0, end: int | None = None) -> list[Span]:
    end = len(text) if end is None else end
    return [(m.start(), m.end()) for m in _WORD.finditer(text, start, end)]


@dataclass(frozen=True)
class Heading:
    pos: int
    level: int
    title: str


class HeadingIndex:
    """Answers "which headings are in force at offset p" for one document."""

    def __init__(self, text: str) -> None:
        self.headings = [
            Heading(m.start(), len(m.group(1)), m.group(2).strip()) for m in _HEADING.finditer(text)
        ]
        self._positions = [h.pos for h in self.headings]

    def path_at(self, pos: int) -> tuple[str, ...]:
        idx = bisect.bisect_right(self._positions, pos)
        stack: list[Heading] = []
        for h in self.headings[:idx]:
            while stack and stack[-1].level >= h.level:
                stack.pop()
            stack.append(h)
        return tuple(h.title for h in stack)


def _sentence_units(text: str, start: int, end: int) -> list[Span]:
    """Split ``text[start:end]`` into lines, then sentences; trims surrounding whitespace."""
    units: list[Span] = []
    pos = start
    for line in text[start:end].split("\n"):
        line_start = pos
        pos += len(line) + 1
        seg_start = line_start
        for m in _SENT_BOUNDARY.finditer(text, line_start, line_start + len(line)):
            units.extend(_trim(text, seg_start, m.start()))
            seg_start = m.end()
        units.extend(_trim(text, seg_start, line_start + len(line)))
    return units


def _trim(text: str, start: int, end: int) -> list[Span]:
    words = word_spans(text, start, end)
    if not words:
        return []
    return [(words[0][0], words[-1][1])]


def _split_long(text: str, units: list[Span], max_words: int) -> list[tuple[int, int, int]]:
    """Return (start, end, n_words) units, splitting any unit longer than ``max_words``."""
    out: list[tuple[int, int, int]] = []
    for s, e in units:
        words = word_spans(text, s, e)
        for i in range(0, len(words), max_words):
            part = words[i : i + max_words]
            out.append((part[0][0], part[-1][1], len(part)))
    return out


def _pack(units: list[tuple[int, int, int]], max_words: int) -> list[Span]:
    """Greedily pack consecutive units into spans of at most ``max_words`` words."""
    spans: list[Span] = []
    cur_start: int | None = None
    cur_end = 0
    cur_words = 0
    for s, e, n in units:
        if cur_start is not None and cur_words + n > max_words:
            spans.append((cur_start, cur_end))
            cur_start = None
        if cur_start is None:
            cur_start, cur_words = s, 0
        cur_end = e
        cur_words += n
    if cur_start is not None:
        spans.append((cur_start, cur_end))
    return spans


class Chunker(ABC):
    name: str

    @abstractmethod
    def spans(self, text: str) -> list[Span]:
        """Character spans for one document, in order."""

    def config(self) -> dict[str, int | str]:
        return {"name": self.name}

    def chunk(self, doc: Document) -> list[Chunk]:
        index = HeadingIndex(doc.text)
        return [
            Chunk(
                chunk_id=f"{doc.doc_id}#{self.name}-{i:04d}",
                doc_id=doc.doc_id,
                strategy=self.name,
                index=i,
                start=s,
                end=e,
                text=doc.text[s:e],
                heading_path=index.path_at(s),
            )
            for i, (s, e) in enumerate(self.spans(doc.text))
        ]

    def chunk_all(self, docs: list[Document]) -> list[Chunk]:
        return [c for d in docs for c in self.chunk(d)]


class FixedWindowChunker(Chunker):
    """Sliding windows of ``size`` words, consecutive windows sharing ``overlap`` words."""

    name = "fixed"

    def __init__(self, size: int = 128, overlap: int = 32) -> None:
        if size < 1 or not 0 <= overlap < size:
            raise ValueError("need size >= 1 and 0 <= overlap < size")
        self.size = size
        self.overlap = overlap

    def config(self) -> dict[str, int | str]:
        return {"name": self.name, "size": self.size, "overlap": self.overlap}

    def spans(self, text: str) -> list[Span]:
        words = word_spans(text)
        if not words:
            return []
        stride = self.size - self.overlap
        spans: list[Span] = []
        i = 0
        while True:
            window = words[i : i + self.size]
            spans.append((window[0][0], window[-1][1]))
            if i + self.size >= len(words):
                break
            i += stride
        return spans


class SentenceChunker(Chunker):
    """Packs whole sentences (and lines) up to ``max_words`` words."""

    name = "sentence"

    def __init__(self, max_words: int = 128) -> None:
        if max_words < 1:
            raise ValueError("max_words must be >= 1")
        self.max_words = max_words

    def config(self) -> dict[str, int | str]:
        return {"name": self.name, "max_words": self.max_words}

    def spans(self, text: str) -> list[Span]:
        units = _split_long(text, _sentence_units(text, 0, len(text)), self.max_words)
        return _pack(units, self.max_words)


class HeadingAwareChunker(Chunker):
    """Packs whole Markdown subsections inside one top-level section.

    Sections start at headings of level <= ``section_level`` (``##`` by default).
    A chunk never spans two sections. Within a section, blocks that start at any
    heading are packed whole up to ``max_words``; a block that is too large is
    split by sentences.
    """

    name = "heading"

    def __init__(self, max_words: int = 128, section_level: int = 2) -> None:
        if max_words < 1:
            raise ValueError("max_words must be >= 1")
        self.max_words = max_words
        self.section_level = section_level

    def config(self) -> dict[str, int | str]:
        return {"name": self.name, "max_words": self.max_words, "section_level": self.section_level}

    def spans(self, text: str) -> list[Span]:
        headings = HeadingIndex(text).headings
        cuts = sorted({0, *(h.pos for h in headings), len(text)})
        section_starts = {0} | {h.pos for h in headings if h.level <= self.section_level}

        spans: list[Span] = []
        section: list[tuple[int, int, int]] = []  # packed units of the current section

        def flush() -> None:
            spans.extend(_pack(section, self.max_words))
            section.clear()

        for a, b in itertools.pairwise(cuts):
            if a in section_starts:
                flush()
            block_words = word_spans(text, a, b)
            if not block_words:
                continue
            if len(block_words) <= self.max_words:
                section.append((block_words[0][0], block_words[-1][1], len(block_words)))
            else:
                # Oversized block: emit sentence-packed pieces on their own.
                flush()
                units = _split_long(text, _sentence_units(text, a, b), self.max_words)
                spans.extend(_pack(units, self.max_words))
        flush()
        return spans


CHUNKERS: dict[str, type[Chunker]] = {
    "fixed": FixedWindowChunker,
    "sentence": SentenceChunker,
    "heading": HeadingAwareChunker,
}


def make_chunker(name: str, max_words: int = 128, overlap: int = 32) -> Chunker:
    if name == "fixed":
        return FixedWindowChunker(size=max_words, overlap=overlap)
    if name == "sentence":
        return SentenceChunker(max_words=max_words)
    if name == "heading":
        return HeadingAwareChunker(max_words=max_words)
    raise ValueError(f"unknown chunker {name!r}; choose from {sorted(CHUNKERS)}")

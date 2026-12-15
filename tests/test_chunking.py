from __future__ import annotations

import itertools
import re

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from retrieval_eval.chunking import (
    FixedWindowChunker,
    HeadingAwareChunker,
    HeadingIndex,
    SentenceChunker,
    make_chunker,
    word_spans,
)
from retrieval_eval.schema import Document

WORDS = st.text(alphabet="abcXYZ019.,;!?:'()-", min_size=1, max_size=8)
SPACES = st.sampled_from([" ", "  ", "\t", "\n", "\n\n", " \n "])


@st.composite
def free_text(draw: st.DrawFn) -> str:
    words = draw(st.lists(WORDS, max_size=80))
    out = []
    for w in words:
        out.append(w)
        out.append(draw(SPACES))
    return draw(st.sampled_from(["", " ", "\n"])) + "".join(out)


@st.composite
def markdown(draw: st.DrawFn) -> str:
    """Markdown-ish documents: headings of levels 1-3 interleaved with free text."""
    parts = []
    for _ in range(draw(st.integers(0, 8))):
        if draw(st.booleans()):
            level = draw(st.integers(1, 3))
            title = draw(st.text(alphabet="abcdef ", min_size=1, max_size=10)).strip() + "x"
            parts.append("#" * level + " " + title)
        parts.append(draw(free_text()))
    return "\n".join(parts)


ALL_CHUNKERS = st.one_of(
    st.builds(FixedWindowChunker, size=st.integers(1, 20), overlap=st.just(0)),
    st.integers(2, 20).flatmap(
        lambda s: st.builds(FixedWindowChunker, size=st.just(s), overlap=st.integers(0, s - 1))
    ),
    st.builds(SentenceChunker, max_words=st.integers(1, 20)),
    st.builds(HeadingAwareChunker, max_words=st.integers(1, 20)),
)


def _doc(text: str) -> Document:
    return Document("d1", "D", text)


@settings(max_examples=300, deadline=None)
@given(text=markdown(), chunker=ALL_CHUNKERS)
def test_offsets_reproduce_text_and_order(text: str, chunker: object) -> None:
    assert hasattr(chunker, "chunk")
    chunks = chunker.chunk(_doc(text))  # type: ignore[attr-defined]
    prev_start = -1
    for i, c in enumerate(chunks):
        assert text[c.start : c.end] == c.text
        assert c.text.strip() == c.text and c.text  # non-empty, trimmed
        assert c.start > prev_start  # strictly ordered starts
        assert c.index == i
        assert c.chunk_id == f"d1#{chunker.name}-{i:04d}"  # type: ignore[attr-defined]
        prev_start = c.start


@settings(max_examples=300, deadline=None)
@given(text=markdown(), chunker=ALL_CHUNKERS)
def test_every_word_is_covered(text: str, chunker: object) -> None:
    chunks = chunker.chunk(_doc(text))  # type: ignore[attr-defined]
    for ws, we in word_spans(text):
        assert any(c.start <= ws and we <= c.end for c in chunks), text[ws:we]


@settings(max_examples=300, deadline=None)
@given(text=markdown(), chunker=ALL_CHUNKERS)
def test_word_limit_and_determinism(text: str, chunker: object) -> None:
    chunks = chunker.chunk(_doc(text))  # type: ignore[attr-defined]
    limit = getattr(chunker, "max_words", None) or chunker.size  # type: ignore[attr-defined]
    for c in chunks:
        assert len(c.text.split()) <= limit
    assert chunks == chunker.chunk(_doc(text))  # type: ignore[attr-defined]


@settings(max_examples=200, deadline=None)
@given(
    n_words=st.integers(1, 200),
    size=st.integers(2, 30),
    data=st.data(),
)
def test_fixed_window_overlap(n_words: int, size: int, data: st.DataObject) -> None:
    overlap = data.draw(st.integers(0, size - 1))
    text = " ".join(f"w{i}" for i in range(n_words))
    chunks = FixedWindowChunker(size, overlap).chunk(_doc(text))
    for a, b in itertools.pairwise(chunks):
        shared = set(a.text.split()) & set(b.text.split())
        assert len(shared) == overlap
        assert len(a.text.split()) == size
    assert chunks[-1].text.split()[-1] == f"w{n_words - 1}"


@settings(max_examples=300, deadline=None)
@given(text=markdown(), max_words=st.integers(1, 25))
def test_heading_chunks_never_cross_sections(text: str, max_words: int) -> None:
    section_starts = [m.start() for m in re.finditer(r"^#{1,2}[ \t]+\S", text, re.MULTILINE)]
    for c in HeadingAwareChunker(max_words).chunk(_doc(text)):
        inside = [p for p in section_starts if c.start < p < c.end]
        assert not inside, (c.text, inside)


def test_heading_path_and_block_packing() -> None:
    text = (
        "# France\n\n## Government\n\n### Capital\nname: Paris\n\n"
        "### Government type\nsemi-presidential republic\n\n## Economy\n\n### GDP\nlarge"
    )
    chunks = HeadingAwareChunker(max_words=50).chunk(_doc(text))
    assert [c.heading_path for c in chunks] == [
        ("France",),
        ("France", "Government"),
        ("France", "Economy"),
    ]
    assert "name: Paris" in chunks[1].text and "semi-presidential" in chunks[1].text
    assert chunks[1].context_text.startswith("France > Government\n")


def test_heading_index_levels() -> None:
    text = "# A\n## B\n### C\nx\n## D\ny"
    idx = HeadingIndex(text)
    assert idx.path_at(text.index("x")) == ("A", "B", "C")
    assert idx.path_at(text.index("y")) == ("A", "D")
    assert idx.path_at(0) == ("A",)


def test_sentence_chunker_keeps_sentences_whole() -> None:
    text = "One two three. Four five six. Seven eight nine."
    chunks = SentenceChunker(max_words=6).chunk(_doc(text))
    assert [c.text for c in chunks] == ["One two three. Four five six.", "Seven eight nine."]


def test_make_chunker_rejects_unknown() -> None:
    with pytest.raises(ValueError):
        make_chunker("nope")
    with pytest.raises(ValueError):
        FixedWindowChunker(4, 4)

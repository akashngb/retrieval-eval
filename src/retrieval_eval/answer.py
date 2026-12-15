"""Answerers: turn a question plus retrieved chunks into an answer with citations.

``ExtractiveAnswerer`` is a deliberately simple heuristic reader used as the
baseline. Its thresholds are fixed constants chosen before any benchmark run.
"""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from retrieval_eval.fields import parse_number
from retrieval_eval.models import TextModel
from retrieval_eval.schema import Answer, Chunk
from retrieval_eval.text import contains_phrase, content_tokens

REFUSAL = "I cannot answer this from the provided documents."

_COMPARISON = re.compile(
    r"\b(?P<dir>larger|higher|longer|greater|bigger|more|smaller|lower|shorter|fewer|less)\b"
    r"(?P<prop>[^:?]*)[:,]?\s+(?P<a>[A-Z][^?]*?) or (?P<b>[A-Z][^?]*?)\?\s*$"
)
_DESCENDING = {"larger", "higher", "longer", "greater", "bigger", "more"}
_PROPER = re.compile(r"\b[A-Z][\w'’.-]*(?:\s+[A-Z][\w'’.-]*)*")
_NUMERIC_CUES = re.compile(
    r"^how (many|much|long|large|big|old)\b|\b(population|area|median age|length|coastline)\b",
    re.IGNORECASE,
)
_KEY_VALUE = re.compile(r"^[A-Za-z][\w ,'()/-]{0,60}: (.+)$")
_NUMBER_WITH_UNIT = re.compile(r"-?\d[\d,]*(?:\.\d+)?(?:\s?(?:sq km|km|years|m)\b)?")
_TRAILING_MEASURE = re.compile(r"\s+-?\d[\d,]*(?:\.\d+)?(?:\s?m)?$")


class Answerer(Protocol):
    name: str

    def answer(self, question: str, chunks: Sequence[Chunk]) -> Answer: ...


@dataclass(frozen=True)
class _Line:
    chunk: Chunk
    rank: int
    order: int
    text: str
    coverage: float
    heading_hits: int
    block_pos: int

    def key(self) -> tuple[float, int, int, int, int]:
        """Higher is better: coverage, heading matches, position in block, retrieval order."""
        return (self.coverage, self.heading_hits, -self.block_pos, -self.rank, -self.order)


@dataclass(frozen=True)
class LocalLine:
    """A line of a chunk with its local context: document title and innermost heading."""

    title: str
    heading: str
    text: str
    block_pos: int  # index under the nearest heading; +100 if that heading is outside the chunk

    @property
    def context(self) -> str:
        return f"{self.title}\n{self.heading}\n{self.text}"


_WH_TYPE = re.compile(r"^\s*(?:which|what)\s+([a-z-]+)", re.IGNORECASE)
_NOT_TYPE_WORDS = {"is", "are", "was", "were", "does", "do", "did", "has", "have", "the"}


def question_entities(question: str) -> list[str]:
    """Capitalised phrases after the first word (the first word is sentence-initial)."""
    first = re.match(r"\s*\S+", question)
    rest_start = first.end() if first else 0
    return [m.group(0).rstrip(".") for m in _PROPER.finditer(question, rest_start)]


def answer_type_word(question: str) -> str | None:
    """The noun after a leading which/what ("Which city ...") names the answer type."""
    m = _WH_TYPE.match(question)
    if m and m.group(1).lower() not in _NOT_TYPE_WORDS:
        return m.group(1).lower()
    return None


def local_lines(chunk: Chunk) -> list[LocalLine]:
    """Split a chunk into sentences/lines, tracking the Markdown heading each one sits under."""
    title = chunk.heading_path[0] if chunk.heading_path else ""
    heading = chunk.heading_path[-1] if len(chunk.heading_path) > 1 else ""
    out: list[LocalLine] = []
    pos = 100  # the chunk starts mid-block until a heading is seen
    for raw in chunk.text.split("\n"):
        line = raw.strip()
        if not line:
            continue
        h = re.match(r"^(#{1,6})\s+(.*)$", line)
        if h:
            if len(h.group(1)) == 1:
                title = h.group(2).strip()
            else:
                heading = h.group(2).strip()
            pos = 0
            continue
        for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z])", line):
            if sent.strip():
                out.append(LocalLine(title, heading, sent.strip(), pos))
                pos += 1
    return out


class ExtractiveAnswerer:
    """Line-level extractive reader with entity gating and a refusal threshold."""

    name = "extractive"

    def __init__(self, top_n: int = 5, min_coverage: float = 0.5) -> None:
        self.top_n = top_n
        self.min_coverage = min_coverage

    def answer(self, question: str, chunks: Sequence[Chunk]) -> Answer:
        chunks = list(chunks)[: self.top_n]
        m = _COMPARISON.search(question)
        if m:
            return self._compare(m, chunks)
        entities = question_entities(question)
        drop = {t for e in entities for t in content_tokens(e)}
        atype = answer_type_word(question)
        if atype:
            drop |= set(content_tokens(atype))
        keywords = [t for t in dict.fromkeys(content_tokens(question)) if t not in drop]
        numeric = bool(_NUMERIC_CUES.search(question))
        best = self._best_line(chunks, entities, keywords, need_number=numeric)
        if best is None or best.coverage < self.min_coverage:
            return Answer(REFUSAL, refused=True)
        kv = _KEY_VALUE.match(best.text)
        value = kv.group(1) if kv else best.text
        if numeric:
            num = _NUMBER_WITH_UNIT.search(value)
            value = num.group(0) if num else value
        else:
            value = re.split(r";| \(", value)[0].strip().rstrip(".")
            value = _TRAILING_MEASURE.sub("", value)
        return Answer(value, refused=False, citations=(best.chunk.chunk_id,))

    def _best_line(
        self,
        chunks: list[Chunk],
        entities: list[str],
        keywords: list[str],
        need_number: bool,
    ) -> _Line | None:
        """Best line (see ``_Line.key``) among lines whose local context names every entity."""
        best: _Line | None = None
        for rank, chunk in enumerate(chunks):
            for order, line in enumerate(local_lines(chunk)):
                if need_number and parse_number(line.text) is None:
                    continue
                if not all(contains_phrase(line.context, e) for e in entities):
                    continue
                head_toks = set(content_tokens(line.heading))
                toks = head_toks | set(content_tokens(line.text))
                hits = sum(1 for k in keywords if k in toks)
                cand = _Line(
                    chunk=chunk,
                    rank=rank,
                    order=order,
                    text=line.text,
                    coverage=hits / len(keywords) if keywords else 1.0,
                    heading_hits=sum(1 for k in keywords if k in head_toks),
                    block_pos=line.block_pos,
                )
                if best is None or cand.key() > best.key():
                    best = cand
        return best

    def _compare(self, m: re.Match[str], chunks: list[Chunk]) -> Answer:
        options = [m.group("a").strip(), m.group("b").strip()]
        keywords = [t for t in content_tokens(m.group("prop")) if t != "country"]
        found: list[tuple[float, Chunk]] = []
        for option in options:
            line = self._best_line(chunks, [option], keywords, need_number=True)
            if line is None or line.coverage < self.min_coverage:
                return Answer(REFUSAL, refused=True)
            kv = _KEY_VALUE.match(line.text)
            number = parse_number(kv.group(1) if kv else line.text)
            assert number is not None
            found.append((number, line.chunk))
        descending = m.group("dir") in _DESCENDING
        pick = 0 if (found[0][0] >= found[1][0]) == descending else 1
        cites = tuple(dict.fromkeys(c.chunk_id for _, c in found))
        return Answer(options[pick], refused=False, citations=cites)


class LLMAnswerer:
    """Answers with a local text model; expects a JSON reply. Not used in the benchmark."""

    name = "llm"
    PROMPT = (
        "Answer the question using only the numbered passages. Reply with JSON: "
        '{{"answer": "...", "citations": [passage numbers]}}. If the passages do not '
        'contain the answer, reply {{"answer": "UNANSWERABLE", "citations": []}}.\n\n'
        "{passages}\n\nQuestion: {question}"
    )

    def __init__(self, model: TextModel, top_n: int = 5) -> None:
        self.model = model
        self.top_n = top_n

    def answer(self, question: str, chunks: Sequence[Chunk]) -> Answer:
        chunks = list(chunks)[: self.top_n]
        passages = "\n\n".join(f"[{i + 1}] {c.context_text}" for i, c in enumerate(chunks))
        raw = self.model.complete(self.PROMPT.format(passages=passages, question=question))
        try:
            match = re.search(r"\{.*\}", raw, re.DOTALL)
            payload = json.loads(match.group(0) if match else raw)
            text = str(payload.get("answer", "")).strip()
            idx = [int(i) for i in payload.get("citations", [])]
        except (ValueError, TypeError, AttributeError):
            return Answer(raw.strip(), refused=False)
        if not text or text.upper() == "UNANSWERABLE":
            return Answer(REFUSAL, refused=True)
        cites = tuple(chunks[i - 1].chunk_id for i in idx if 1 <= i <= len(chunks))
        return Answer(text, refused=False, citations=cites)

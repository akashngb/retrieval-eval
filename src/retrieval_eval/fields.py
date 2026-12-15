"""Locate Factbook fields in rendered Markdown and return exact answer spans.

Each field is a ``### Heading`` block. A value is either the first line of the
block or the line ``key: value``. Extraction returns character offsets into the
document so gold evidence always points at source text.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

from retrieval_eval.schema import AnswerKind, Document

_NUM = r"\d[\d,]*(?:\.\d+)?"


@dataclass(frozen=True)
class FieldValue:
    field: str
    doc_id: str
    answer: str  # surface form used as the reference answer
    kind: AnswerKind
    number: float | None
    aliases: tuple[str, ...]
    line_start: int  # evidence span: the whole line
    line_end: int
    value_start: int  # the answer itself inside the line
    value_end: int
    block: str  # the whole ``###`` block, used to plant near-miss documents


Parser = Callable[[str], tuple[str, float | None, tuple[str, ...]] | None]


def parse_number(text: str) -> float | None:
    m = re.search(_NUM, text)
    return float(m.group(0).replace(",", "")) if m else None


def _clean_name(value: str, max_words: int) -> tuple[str, float | None, tuple[str, ...]] | None:
    if any(ch in value for ch in ";()[]") or "note" in value.lower():
        return None
    if not 1 <= len(value.split()) <= max_words or not value[:1].isupper():
        return None
    return value, None, ()


def _capital(v: str) -> tuple[str, float | None, tuple[str, ...]] | None:
    return _clean_name(v, 4)


def _numeric(unit_pattern: str, unit: str) -> Parser:
    rx = re.compile(rf"^({_NUM}){unit_pattern}")

    def parse(v: str) -> tuple[str, float | None, tuple[str, ...]] | None:
        m = rx.match(v)
        if not m:
            return None
        number = float(m.group(1).replace(",", ""))
        surface = f"{m.group(1)}{unit}"
        return surface, number, (m.group(1),)

    return parse


def _internet_code(v: str) -> tuple[str, float | None, tuple[str, ...]] | None:
    return (v, None, (v.lstrip("."),)) if re.fullmatch(r"\.[a-z]{2}", v) else None


def _highest_point(v: str) -> tuple[str, float | None, tuple[str, ...]] | None:
    m = re.match(rf"^(.+?)\s+-?{_NUM}(?: m)?$", v)
    if not m:
        return None
    parsed = _clean_name(m.group(1), 5)
    return (parsed[0], None, (v,)) if parsed else None


def _government_type(v: str) -> tuple[str, float | None, tuple[str, ...]] | None:
    if any(ch in v for ch in ";(),") or not 1 <= len(v.split()) <= 5 or not v.islower():
        return None
    return v, None, ()


@dataclass(frozen=True)
class FieldSpec:
    name: str
    section: str  # ``##`` section the field lives in
    heading: str  # ``###`` heading
    key: str | None  # ``key:`` prefix of the value line, or None for the first line
    kind: AnswerKind
    parse: Parser
    questions: tuple[str, ...]  # single-hop paraphrases, ``{c}`` = country
    bridge_phrase: str  # "the {bridge_phrase} of the country whose capital is X"
    comparison: str | None = None  # comparison question, ``{a}``/``{b}``; numeric fields only


FIELDS: tuple[FieldSpec, ...] = (
    FieldSpec(
        "capital",
        "Government",
        "Capital",
        "name",
        "text",
        _capital,
        (
            "What is the capital of {c}?",
            "Which city is the capital of {c}?",
            "Name the capital city of {c}.",
        ),
        "capital",
    ),
    FieldSpec(
        "population",
        "People and Society",
        "Population",
        "total",
        "number",
        _numeric(r"", ""),
        (
            "What is the estimated total population of {c}?",
            "How many people live in {c}, according to the latest estimate?",
            "What is the population of {c}?",
        ),
        "estimated total population",
        "Which country has the larger population: {a} or {b}?",
    ),
    FieldSpec(
        "area",
        "Geography",
        "Area",
        "total",
        "number",
        _numeric(r" sq km", " sq km"),
        (
            "What is the total area of {c} in square kilometres?",
            "How large is {c} in total area?",
            "What is the total area of {c}?",
        ),
        "total area",
        "Which country has the larger total area: {a} or {b}?",
    ),
    FieldSpec(
        "internet_code",
        "Communications",
        "Internet country code",
        None,
        "text",
        _internet_code,
        (
            "What is the internet country code of {c}?",
            "Which top-level internet domain is assigned to {c}?",
        ),
        "internet country code",
    ),
    FieldSpec(
        "highest_point",
        "Geography",
        "Elevation",
        "highest point",
        "text",
        _highest_point,
        (
            "What is the highest point in {c}?",
            "Which is the highest point of {c}?",
            "Name the highest elevation point in {c}.",
        ),
        "highest point",
    ),
    FieldSpec(
        "median_age",
        "People and Society",
        "Median age",
        "total",
        "number",
        _numeric(r" years", " years"),
        (
            "What is the median age in {c}?",
            "What is the overall median age of the population of {c}?",
        ),
        "median age",
        "Which country has the higher median age: {a} or {b}?",
    ),
    FieldSpec(
        "government_type",
        "Government",
        "Government type",
        None,
        "text",
        _government_type,
        (
            "What type of government does {c} have?",
            "What is the government type of {c}?",
        ),
        "government type",
    ),
    FieldSpec(
        "coastline",
        "Geography",
        "Coastline",
        None,
        "number",
        _numeric(r" km", " km"),
        (
            "How long is the coastline of {c}?",
            "What is the length of the coastline of {c}?",
        ),
        "coastline length",
        "Which country has the longer coastline: {a} or {b}?",
    ),
)
FIELDS_BY_NAME = {f.name: f for f in FIELDS}


def _block(text: str, section: str, heading: str) -> tuple[int, int] | None:
    sec = re.search(rf"^## {re.escape(section)}\n", text, re.MULTILINE)
    if not sec:
        return None
    sec_end_m = re.compile(r"^## ", re.MULTILINE).search(text, sec.end())
    sec_end = sec_end_m.start() if sec_end_m else len(text)
    m = re.compile(rf"^### {re.escape(heading)}\n", re.MULTILINE).search(text, sec.end(), sec_end)
    if not m:
        return None
    nxt = re.compile(r"^#{1,6} ", re.MULTILINE).search(text, m.end())
    end = nxt.start() if nxt else len(text)
    return m.end(), end


def extract(doc: Document, spec: FieldSpec) -> FieldValue | None:
    """Return the field's value with offsets, or None if absent or not clean enough."""
    span = _block(doc.text, spec.section, spec.heading)
    if span is None:
        return None
    b_start, b_end = span
    pos = b_start
    for line in doc.text[b_start:b_end].split("\n"):
        line_start, pos = pos, pos + len(line) + 1
        if not line.strip():
            continue
        if spec.key is None:
            value_offset = 0
        elif line.startswith(spec.key + ": "):
            value_offset = len(spec.key) + 2
        else:
            continue
        value = line[value_offset:].strip()
        parsed = spec.parse(value)
        if parsed is None:
            return None
        answer, number, aliases = parsed
        rel = line.find(answer, value_offset)
        if rel < 0:  # answer surface must be a literal substring of the line
            return None
        block = doc.text[b_start - len(f"### {spec.heading}\n") : b_end].strip()
        return FieldValue(
            field=spec.name,
            doc_id=doc.doc_id,
            answer=answer,
            kind=spec.kind,
            number=number,
            aliases=aliases,
            line_start=line_start,
            line_end=line_start + len(line),
            value_start=line_start + rel,
            value_end=line_start + rel + len(answer),
            block=block,
        )
    return None

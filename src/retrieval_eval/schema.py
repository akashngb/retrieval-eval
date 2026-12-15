"""Core data model. Every artifact on disk is JSON Lines of these records."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

Category = Literal["single_hop", "multi_hop", "unanswerable", "adversarial"]
CATEGORIES: tuple[Category, ...] = ("single_hop", "multi_hop", "unanswerable", "adversarial")
AnswerKind = Literal["text", "number", "choice", "refusal"]


@dataclass(frozen=True)
class Document:
    doc_id: str
    title: str
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Document:
        return cls(d["doc_id"], d["title"], d["text"], dict(d.get("metadata", {})))


@dataclass(frozen=True)
class Chunk:
    """A contiguous span of a document. ``text == doc.text[start:end]`` always holds."""

    chunk_id: str
    doc_id: str
    strategy: str
    index: int
    start: int
    end: int
    text: str
    heading_path: tuple[str, ...] = ()

    @property
    def context_text(self) -> str:
        """Text that retrievers index: heading path followed by the chunk text."""
        if not self.heading_path:
            return self.text
        return " > ".join(self.heading_path) + "\n" + self.text

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["heading_path"] = list(self.heading_path)
        return d

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Chunk:
        return cls(
            chunk_id=d["chunk_id"],
            doc_id=d["doc_id"],
            strategy=d["strategy"],
            index=int(d["index"]),
            start=int(d["start"]),
            end=int(d["end"]),
            text=d["text"],
            heading_path=tuple(d.get("heading_path", ())),
        )


@dataclass(frozen=True)
class Evidence:
    """Gold evidence: the source line ``[start, end)`` and the answer value inside it.

    A chunk supports this evidence when it contains the whole value span.
    """

    doc_id: str
    start: int
    end: int
    value_start: int
    value_end: int

    def overlaps(self, chunk: Chunk) -> bool:
        return chunk.doc_id == self.doc_id and chunk.start < self.end and self.start < chunk.end

    def supported_by(self, chunk: Chunk) -> bool:
        return (
            chunk.doc_id == self.doc_id
            and chunk.start <= self.value_start
            and self.value_end <= chunk.end
        )


@dataclass(frozen=True)
class ReferenceAnswer:
    """Graded reference. ``kind`` selects the grading rule (see ``scoring.grade_answer``)."""

    text: str
    kind: AnswerKind
    aliases: tuple[str, ...] = ()
    options: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "text": self.text,
            "kind": self.kind,
            "aliases": list(self.aliases),
            "options": list(self.options),
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> ReferenceAnswer:
        return cls(
            text=d["text"],
            kind=d["kind"],
            aliases=tuple(d.get("aliases", ())),
            options=tuple(d.get("options", ())),
        )


@dataclass(frozen=True)
class Question:
    qid: str
    category: Category
    template: str
    question: str
    reference: ReferenceAnswer
    evidence: tuple[Evidence, ...] = ()
    # strategy -> one group of chunk ids per evidence span
    supporting_chunk_ids: dict[str, tuple[tuple[str, ...], ...]] = field(default_factory=dict)
    distractor_doc_ids: tuple[str, ...] = ()
    meta: dict[str, Any] = field(default_factory=dict)

    def support_for(self, strategy: str) -> tuple[tuple[str, ...], ...]:
        if strategy not in self.supporting_chunk_ids:
            raise KeyError(f"question {self.qid} has no supporting chunks for {strategy!r}")
        return self.supporting_chunk_ids[strategy]

    @property
    def answerable(self) -> bool:
        return self.reference.kind != "refusal"

    def to_dict(self) -> dict[str, Any]:
        return {
            "qid": self.qid,
            "category": self.category,
            "template": self.template,
            "question": self.question,
            "reference": self.reference.to_dict(),
            "evidence": [asdict(e) for e in self.evidence],
            "supporting_chunk_ids": {
                k: [list(g) for g in v] for k, v in self.supporting_chunk_ids.items()
            },
            "distractor_doc_ids": list(self.distractor_doc_ids),
            "meta": self.meta,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Question:
        return cls(
            qid=d["qid"],
            category=d["category"],
            template=d["template"],
            question=d["question"],
            reference=ReferenceAnswer.from_dict(d["reference"]),
            evidence=tuple(Evidence(**e) for e in d.get("evidence", ())),
            supporting_chunk_ids={
                k: tuple(tuple(g) for g in v) for k, v in d.get("supporting_chunk_ids", {}).items()
            },
            distractor_doc_ids=tuple(d.get("distractor_doc_ids", ())),
            meta=dict(d.get("meta", {})),
        )


@dataclass(frozen=True)
class Retrieved:
    chunk_id: str
    score: float


@dataclass(frozen=True)
class Answer:
    text: str
    refused: bool
    citations: tuple[str, ...] = ()


@dataclass(frozen=True)
class Prediction:
    qid: str
    retrieved: tuple[Retrieved, ...]
    answer: Answer

    def to_dict(self) -> dict[str, Any]:
        return {
            "qid": self.qid,
            "retrieved": [[r.chunk_id, round(r.score, 6)] for r in self.retrieved],
            "answer": self.answer.text,
            "refused": self.answer.refused,
            "citations": list(self.answer.citations),
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Prediction:
        return cls(
            qid=d["qid"],
            retrieved=tuple(Retrieved(c, float(s)) for c, s in d["retrieved"]),
            answer=Answer(d["answer"], bool(d["refused"]), tuple(d.get("citations", ()))),
        )

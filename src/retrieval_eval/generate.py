"""Question generation: four categories, each with a graded reference and gold evidence.

The default ``TemplateGenerator`` is free and deterministic given a seed. Other
generators (for example ``ParaphrasingGenerator`` with a local model) plug in
through the ``QuestionGenerator`` protocol.
"""

from __future__ import annotations

import random
import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from typing import Protocol

from retrieval_eval.chunking import Chunker
from retrieval_eval.fields import FIELDS, FIELDS_BY_NAME, FieldValue, extract
from retrieval_eval.models import TextModel
from retrieval_eval.schema import Chunk, Document, Evidence, Question, ReferenceAnswer
from retrieval_eval.text import contains_phrase, normalize

NEAR_MISS_MODIFIERS = ("Greater", "Upper", "Outer", "Lesser")
NUMERIC_FIELDS = tuple(f.name for f in FIELDS if f.comparison)


@dataclass(frozen=True)
class GenerationConfig:
    seed: int = 13
    n_single_hop: int = 150
    n_multi_hop: int = 150
    n_unanswerable: int = 100
    n_adversarial: int = 150
    adversarial_pool_fraction: float = 0.3
    min_comparison_gap: float = 0.05


@dataclass
class GeneratedSet:
    questions: list[Question]
    planted_docs: list[Document]
    stats: dict[str, int] = field(default_factory=dict)


class QuestionGenerator(Protocol):
    def generate(self, corpus: Sequence[Document], holdout: Sequence[Document]) -> GeneratedSet: ...


def _evidence(v: FieldValue) -> Evidence:
    return Evidence(v.doc_id, v.line_start, v.line_end, v.value_start, v.value_end)


def _reference(v: FieldValue) -> ReferenceAnswer:
    return ReferenceAnswer(text=v.answer, kind=v.kind, aliases=v.aliases)


def _stratified(
    candidates: dict[str, list[Question]], n: int, rng: random.Random
) -> list[Question]:
    """Round-robin over fields (in a fixed order) so every category has a similar field mix."""
    pools = {k: rng.sample(v, len(v)) for k, v in sorted(candidates.items()) if v}
    out: list[Question] = []
    while len(out) < n and any(pools.values()):
        for key in sorted(pools):
            if pools[key] and len(out) < n:
                out.append(pools[key].pop())
    return out


class TemplateGenerator:
    """Template-based generator over Factbook documents."""

    def __init__(self, config: GenerationConfig | None = None) -> None:
        self.config = config or GenerationConfig()

    # -- public -------------------------------------------------------------
    def generate(self, corpus: Sequence[Document], holdout: Sequence[Document]) -> GeneratedSet:
        cfg = self.config
        rng = random.Random(cfg.seed)
        stats: Counter[str] = Counter()

        docs = sorted(corpus, key=lambda d: d.doc_id)
        values = {d.doc_id: {f.name: extract(d, f) for f in FIELDS} for d in docs}
        titles = {d.doc_id: d.title for d in docs}

        order = [d.doc_id for d in docs]
        rng.shuffle(order)
        n_adv = round(len(order) * cfg.adversarial_pool_fraction)
        adv_pool, main_pool = sorted(order[:n_adv]), sorted(order[n_adv:])

        single = self._single_hop(main_pool, values, titles, rng)
        questions = _stratified(single, cfg.n_single_hop, rng)

        bridge, comparison = self._multi_hop(main_pool, values, titles, docs, rng, stats)
        n_bridge = cfg.n_multi_hop // 2
        questions += _stratified(bridge, n_bridge, rng)
        questions += _stratified(comparison, cfg.n_multi_hop - n_bridge, rng)

        adversarial = self._single_hop(adv_pool, values, titles, rng, category="adversarial")
        chosen_adv = _stratified(adversarial, cfg.n_adversarial, rng)
        adv_questions, planted = self._plant(chosen_adv, values, titles, main_pool, rng, stats)
        questions += adv_questions

        all_text = [d.text for d in docs] + [d.text for d in planted]
        unans = self._unanswerable(holdout, all_text, set(titles.values()), rng, stats)
        questions += _stratified(unans, cfg.n_unanswerable, rng)

        questions = self._dedupe(questions, stats)
        for q in questions:
            stats[f"category:{q.category}"] += 1
        return GeneratedSet(questions, planted, dict(sorted(stats.items())))

    # -- categories -----------------------------------------------------------
    def _single_hop(
        self,
        pool: list[str],
        values: dict[str, dict[str, FieldValue | None]],
        titles: dict[str, str],
        rng: random.Random,
        category: str = "single_hop",
    ) -> dict[str, list[Question]]:
        abbr = "sh" if category == "single_hop" else "adv"
        out: dict[str, list[Question]] = {}
        for doc_id in pool:
            for spec in FIELDS:
                v = values[doc_id][spec.name]
                if v is None:
                    continue
                text = rng.choice(spec.questions).format(c=titles[doc_id])
                out.setdefault(spec.name, []).append(
                    Question(
                        qid=f"{abbr}-{spec.name}-{doc_id}",
                        category="single_hop" if category == "single_hop" else "adversarial",
                        template=f"{abbr}:{spec.name}",
                        question=text,
                        reference=_reference(v),
                        evidence=(_evidence(v),),
                        meta={"country": titles[doc_id], "field": spec.name},
                    )
                )
        return out

    def _multi_hop(
        self,
        pool: list[str],
        values: dict[str, dict[str, FieldValue | None]],
        titles: dict[str, str],
        docs: list[Document],
        rng: random.Random,
        stats: Counter[str],
    ) -> tuple[dict[str, list[Question]], dict[str, list[Question]]]:
        # Bridge: the question names the capital, the answer lives in another field.
        capital_counts = Counter(
            normalize(v["capital"].answer) for v in values.values() if v["capital"] is not None
        )
        bridge: dict[str, list[Question]] = {}
        for doc_id in pool:
            cap = values[doc_id]["capital"]
            if cap is None:
                continue
            name = titles[doc_id]
            if (
                capital_counts[normalize(cap.answer)] > 1
                or contains_phrase(cap.answer, name)
                or contains_phrase(name, cap.answer)
                or any(contains_phrase(t, cap.answer) for t in titles.values())
            ):
                stats["dropped:bridge_ambiguous_capital"] += 1
                continue
            for spec in FIELDS:
                v = values[doc_id][spec.name]
                if spec.name == "capital" or v is None:
                    continue
                text = (
                    f"What is the {spec.bridge_phrase} of the country "
                    f"whose capital is {cap.answer}?"
                )
                bridge.setdefault(spec.name, []).append(
                    Question(
                        qid=f"mh-bridge-{spec.name}-{doc_id}",
                        category="multi_hop",
                        template=f"mh:bridge:{spec.name}",
                        question=text,
                        reference=_reference(v),
                        evidence=(_evidence(cap), _evidence(v)),
                        meta={"country": name, "field": spec.name, "bridge": cap.answer},
                    )
                )

        # Comparison: two countries, one numeric field, answer is a country name.
        comparison: dict[str, list[Question]] = {}
        for fname in NUMERIC_FIELDS:
            spec = FIELDS_BY_NAME[fname]
            assert spec.comparison is not None
            eligible = [d for d in pool if values[d][fname] is not None]
            pairs = [(a, b) for i, a in enumerate(eligible) for b in eligible[i + 1 :]]
            rng.shuffle(pairs)
            used: set[str] = set()
            for a, b in pairs:
                if a in used or b in used:
                    continue
                va, vb = values[a][fname], values[b][fname]
                assert va is not None and vb is not None
                assert va.number is not None and vb.number is not None
                hi, lo = max(va.number, vb.number), min(va.number, vb.number)
                if hi == 0 or (hi - lo) / hi < self.config.min_comparison_gap:
                    stats["dropped:comparison_too_close"] += 1
                    continue
                used |= {a, b}
                winner = a if va.number > vb.number else b
                first, second = (a, b) if rng.random() < 0.5 else (b, a)
                options = (titles[first], titles[second])
                comparison.setdefault(fname, []).append(
                    Question(
                        qid=f"mh-compare-{fname}-{first}-{second}",
                        category="multi_hop",
                        template=f"mh:compare:{fname}",
                        question=spec.comparison.format(a=options[0], b=options[1]),
                        reference=ReferenceAnswer(titles[winner], "choice", options=options),
                        evidence=(_evidence(va), _evidence(vb)),
                        meta={
                            "field": fname,
                            "values": {titles[a]: va.answer, titles[b]: vb.answer},
                        },
                    )
                )
        return bridge, comparison

    def _plant(
        self,
        chosen: list[Question],
        values: dict[str, dict[str, FieldValue | None]],
        titles: dict[str, str],
        donor_pool: list[str],
        rng: random.Random,
        stats: Counter[str],
    ) -> tuple[list[Question], list[Document]]:
        """Plant one near-miss document per adversarial question."""
        real_names = {normalize(t) for t in titles.values()}
        questions: list[Question] = []
        planted: list[Document] = []
        for q in sorted(chosen, key=lambda q: q.qid):
            fname = q.meta["field"]
            spec = FIELDS_BY_NAME[fname]
            target = q.meta["country"]
            base = re.sub(r"^The ", "", target)
            modifiers = [
                m for m in NEAR_MISS_MODIFIERS if normalize(f"{m} {base}") not in real_names
            ]
            near = f"{rng.choice(modifiers)} {base}"
            donors = [
                d
                for d in donor_pool
                if (dv := values[d][fname]) is not None
                and normalize(dv.answer) != normalize(q.reference.text)
                and not contains_phrase(dv.block, q.reference.text)
            ]
            if not donors:
                stats["dropped:adversarial_no_donor"] += 1
                continue
            donor_id = rng.choice(donors)
            donor = values[donor_id][fname]
            assert donor is not None
            pid = f"planted-{len(planted):03d}"
            # The donor's own name would leak a real entity into the fictional document.
            block = re.sub(rf"(?<!\w){re.escape(titles[donor_id])}(?!\w)", near, donor.block)
            text = f"# {near}\n\n## {spec.section}\n\n{block}\n"
            planted.append(
                Document(
                    doc_id=pid,
                    title=near,
                    text=text,
                    metadata={
                        "planted": True,
                        "near_miss_of": target,
                        "target_qid": q.qid,
                        "planted_value": donor.answer,
                        "value_from": titles[donor_id],
                    },
                )
            )
            questions.append(
                Question(
                    qid=q.qid,
                    category="adversarial",
                    template=q.template,
                    question=q.question,
                    reference=q.reference,
                    evidence=q.evidence,
                    distractor_doc_ids=(pid,),
                    meta={**q.meta, "near_miss": near, "planted_value": donor.answer},
                )
            )
        return questions, planted

    def _unanswerable(
        self,
        holdout: Sequence[Document],
        corpus_texts: list[str],
        corpus_titles: set[str],
        rng: random.Random,
        stats: Counter[str],
    ) -> dict[str, list[Question]]:
        out: dict[str, list[Question]] = {}
        for doc in sorted(holdout, key=lambda d: d.doc_id):
            if doc.title in corpus_titles:
                stats["dropped:unanswerable_title_in_corpus"] += 1
                continue
            for spec in FIELDS:
                v = extract(doc, spec)
                if v is None:
                    continue
                if any(contains_phrase(t, v.answer) for t in corpus_texts):
                    stats["dropped:unanswerable_value_in_corpus"] += 1
                    continue
                out.setdefault(spec.name, []).append(
                    Question(
                        qid=f"un-{spec.name}-{doc.doc_id}",
                        category="unanswerable",
                        template=f"un:{spec.name}",
                        question=rng.choice(spec.questions).format(c=doc.title),
                        reference=ReferenceAnswer(text="", kind="refusal"),
                        meta={
                            "country": doc.title,
                            "field": spec.name,
                            "true_value_outside_corpus": v.answer,
                        },
                    )
                )
        return out

    @staticmethod
    def _dedupe(questions: list[Question], stats: Counter[str]) -> list[Question]:
        seen: set[str] = set()
        out = []
        for q in questions:
            key = normalize(q.question)
            if key in seen:
                stats["dropped:duplicate_question"] += 1
                continue
            seen.add(key)
            out.append(q)
        return out


class ParaphrasingGenerator:
    """Wraps another generator and asks a local text model to reword each question.

    Gold evidence and references are kept from the base generator, so labels stay
    grounded. A paraphrase is rejected (the template wording is kept) if it drops
    an entity named in the original question or is not a question.
    """

    PROMPT = (
        "Rewrite the question below so it asks for exactly the same fact. Keep every "
        "proper noun unchanged. Reply with the rewritten question only.\n\nQuestion: {q}"
    )

    def __init__(self, base: QuestionGenerator, model: TextModel) -> None:
        self.base = base
        self.model = model

    def generate(self, corpus: Sequence[Document], holdout: Sequence[Document]) -> GeneratedSet:
        result = self.base.generate(corpus, holdout)
        out = []
        for q in result.questions:
            candidate = self.model.complete(self.PROMPT.format(q=q.question)).strip()
            names = re.findall(r"\b[A-Z][\w'-]+(?: [A-Z][\w'-]+)*", q.question[1:])
            if candidate.endswith("?") and all(n in candidate for n in names):
                q = replace(q, question=candidate)
                result.stats["paraphrased"] = result.stats.get("paraphrased", 0) + 1
            else:
                result.stats["paraphrase_rejected"] = result.stats.get("paraphrase_rejected", 0) + 1
            out.append(q)
        result.questions = out
        return result


def attach_supporting_chunks(
    questions: list[Question], chunks_by_strategy: dict[str, list[Chunk]]
) -> list[Question]:
    """Resolve each evidence span to the chunk ids that contain its answer value, per strategy."""
    out = []
    for q in questions:
        support: dict[str, tuple[tuple[str, ...], ...]] = {}
        for strategy, chunks in chunks_by_strategy.items():
            by_doc: dict[str, list[Chunk]] = {}
            for c in chunks:
                by_doc.setdefault(c.doc_id, []).append(c)
            groups = []
            for ev in q.evidence:
                cands = by_doc.get(ev.doc_id, [])
                ids = tuple(c.chunk_id for c in cands if ev.supported_by(c))
                if not ids:  # value split across a boundary: fall back to overlap
                    ids = tuple(c.chunk_id for c in cands if ev.overlaps(c))
                groups.append(ids)
            support[strategy] = tuple(groups)
        out.append(replace(q, supporting_chunk_ids=support))
    return out


def chunk_documents(
    docs: Sequence[Document], chunkers: Sequence[Chunker]
) -> dict[str, list[Chunk]]:
    return {c.name: c.chunk_all(list(docs)) for c in chunkers}

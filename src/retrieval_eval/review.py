"""Hand-check support: review sheets for generated items and for citations, plus agreement.

Workflow:
1. ``item_sheet`` / ``attribution_sheet`` write a Markdown sheet and a JSONL label template.
2. A person fills ``valid`` / ``supports`` in the template (true or false) and adds a note.
3. ``item_validity`` / ``attribution_agreement`` summarise the labels.
"""

from __future__ import annotations

import random
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from retrieval_eval.jsonio import read_json, read_jsonl, write_jsonl
from retrieval_eval.pipeline import load_all_chunks, load_corpus, load_dataset
from retrieval_eval.schema import CATEGORIES, Prediction, Question
from retrieval_eval.scoring import grade_answer


def sample_questions(questions: Sequence[Question], per_category: int, seed: int) -> list[Question]:
    rng = random.Random(seed)
    out: list[Question] = []
    for cat in CATEGORIES:
        pool = sorted((q for q in questions if q.category == cat), key=lambda q: q.qid)
        out += rng.sample(pool, min(per_category, len(pool)))
    return out


def item_sheet(
    corpus_dir: Path,
    dataset_dir: Path,
    out_md: Path,
    out_labels: Path,
    per_category: int,
    seed: int,
) -> int:
    docs, _, _ = load_corpus(corpus_dir)
    questions, planted, _ = load_dataset(dataset_dir)
    text = {d.doc_id: d for d in [*docs, *planted]}
    sample = sample_questions(questions, per_category, seed)
    lines = [
        "# Item review sheet",
        "",
        f"Seed {seed}, {per_category} items per category. For each item decide whether the",
        "question is well-formed, the reference answer is correct given the evidence, and",
        "(adversarial) the planted passage is a genuine near miss that does not answer it.",
        "",
    ]
    for q in sample:
        lines += [f"## `{q.qid}` ({q.category})", "", f"**Q:** {q.question}", ""]
        ref = q.reference
        shown = "(refuse)" if ref.kind == "refusal" else ref.text
        lines.append(f"**Reference ({ref.kind}):** {shown}")
        if ref.aliases:
            lines.append(f" — aliases: {', '.join(ref.aliases)}")
        lines.append("")
        for ev in q.evidence:
            d = text[ev.doc_id]
            lines.append(f"- evidence in *{d.title}*: `{d.text[ev.start : ev.end]}`")
        for pid in q.distractor_doc_ids:
            body = text[pid].text.strip().replace("\n", " ⏎ ")
            lines.append(f"- planted *{text[pid].title}*: `{body[:300]}`")
        if q.category == "unanswerable":
            lines.append(f"- value outside corpus: `{q.meta.get('true_value_outside_corpus')}`")
        lines.append("")
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(lines), "utf-8")
    write_jsonl(out_labels, ({"qid": q.qid, "valid": None, "note": ""} for q in sample))
    return len(sample)


def item_validity(labels_path: Path, dataset_dir: Path) -> dict[str, Any]:
    questions, _, _ = load_dataset(dataset_dir)
    cat = {q.qid: q.category for q in questions}
    labels = read_jsonl(labels_path, lambda d: d)
    by_cat: dict[str, Counter[str]] = {}
    for lab in labels:
        if lab["valid"] is None:
            continue
        c = by_cat.setdefault(cat[lab["qid"]], Counter())
        c["valid" if lab["valid"] else "invalid"] += 1
    total = sum((c for c in by_cat.values()), Counter())
    return {
        "per_category": {k: dict(v) for k, v in sorted(by_cat.items())},
        "n_labelled": total["valid"] + total["invalid"],
        "valid_rate": total["valid"] / max(1, total["valid"] + total["invalid"]),
        "invalid": [lab for lab in labels if lab["valid"] is False],
    }


def attribution_sheet(
    corpus_dir: Path,
    dataset_dir: Path,
    run_dir: Path,
    out_md: Path,
    out_labels: Path,
    n: int,
    seed: int,
) -> int:
    """Sample (question, cited chunk) pairs from a run for hand labelling."""
    config = read_json(run_dir / "config.json")
    chunks = {c.chunk_id: c for c in load_all_chunks(corpus_dir, dataset_dir, config["chunker"])}
    questions = {q.qid: q for q in load_dataset(dataset_dir)[0]}
    preds = read_jsonl(run_dir / "predictions.jsonl", Prediction.from_dict)
    pairs = sorted(
        (p.qid, cid) for p in preds if not p.answer.refused for cid in p.answer.citations
    )
    rng = random.Random(seed)
    sample = rng.sample(pairs, min(n, len(pairs)))
    answers = {p.qid: p.answer.text for p in preds}
    lines = [
        "# Attribution review sheet",
        "",
        f"Run `{run_dir.name}`, seed {seed}. Label `supports: true` when the cited passage, read",
        'on its own, states the claim "the answer to Q is A" for the entity the question asks',
        "about. For comparison and bridge questions no single passage can state the whole claim:",
        "label `true` when the passage correctly states one of the facts the (correct) answer",
        "depends on, for the right entity. Do not use outside knowledge.",
        "",
    ]
    for qid, cid in sample:
        q, c = questions[qid], chunks[cid]
        lines += [
            f"## `{qid}` / `{cid}`",
            "",
            f"**Q:** {q.question}  ",
            f"**A:** {answers[qid]}",
            "",
            "```",
            c.context_text,
            "```",
            "",
        ]
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(lines), "utf-8")
    write_jsonl(
        out_labels, ({"qid": q, "chunk_id": c, "supports": None, "note": ""} for q, c in sample)
    )
    return len(sample)


def scorer_attribution_verdict(q: Question, pred: Prediction, chunk_id: str, strategy: str) -> bool:
    """The deterministic scorer's per-citation decision (mirrors ``scoring.score_question``)."""
    gold = {cid for g in q.support_for(strategy) for cid in g} if q.answerable else set()
    correct = grade_answer(q.reference, pred.answer.text, pred.answer.refused) > 0
    return correct and chunk_id in gold


def cohen_kappa(a: Sequence[bool], b: Sequence[bool]) -> float:
    n = len(a)
    if n == 0:
        raise ValueError("no labels")
    po = sum(x == y for x, y in zip(a, b, strict=True)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def attribution_agreement(labels_path: Path, dataset_dir: Path, run_dir: Path) -> dict[str, Any]:
    config = read_json(run_dir / "config.json")
    questions = {q.qid: q for q in load_dataset(dataset_dir)[0]}
    preds = {p.qid: p for p in read_jsonl(run_dir / "predictions.jsonl", Prediction.from_dict)}
    labels = [lab for lab in read_jsonl(labels_path, lambda d: d) if lab["supports"] is not None]
    human = [bool(lab["supports"]) for lab in labels]
    scorer = [
        scorer_attribution_verdict(
            questions[lab["qid"]], preds[lab["qid"]], lab["chunk_id"], config["chunker"]
        )
        for lab in labels
    ]
    disagreements = [
        {**lab, "scorer": s} for lab, h, s in zip(labels, human, scorer, strict=True) if h != s
    ]
    return {
        "n": len(labels),
        "hand_supported": sum(human),
        "scorer_supported": sum(scorer),
        "accuracy": sum(h == s for h, s in zip(human, scorer, strict=True)) / len(labels),
        "cohen_kappa": cohen_kappa(human, scorer),
        "disagreements": disagreements,
    }

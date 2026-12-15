"""Automatic item checks, re-runnable on any dataset on disk (``reval validate``)."""

from __future__ import annotations

from pathlib import Path

from retrieval_eval.pipeline import load_all_chunks, load_corpus, load_dataset
from retrieval_eval.text import contains_phrase, normalize


def validate_dataset(corpus_dir: Path, dataset_dir: Path) -> list[str]:
    docs, _, manifest = load_corpus(corpus_dir)
    questions, planted, _ = load_dataset(dataset_dir)
    text = {d.doc_id: d.text for d in [*docs, *planted]}
    titles = {d.title for d in docs}
    planted_by_id = {d.doc_id: d for d in planted}
    problems: list[str] = []

    if len({q.qid for q in questions}) != len(questions):
        problems.append("duplicate qids")
    if len({normalize(q.question) for q in questions}) != len(questions):
        problems.append("duplicate question texts")

    strategies = [c["name"] for c in manifest["chunkers"]]
    chunks = {
        s: {c.chunk_id: c for c in load_all_chunks(corpus_dir, dataset_dir, s)} for s in strategies
    }

    for q in questions:
        tag = f"{q.qid}:"
        if q.category == "unanswerable":
            value = str(q.meta.get("true_value_outside_corpus", ""))
            if q.evidence or q.reference.kind != "refusal":
                problems.append(f"{tag} unanswerable item has evidence or a non-refusal reference")
            if q.meta.get("country") in titles:
                problems.append(f"{tag} holdout country is a corpus document")
            if any(contains_phrase(t, value) for t in text.values()):
                problems.append(f"{tag} answer value {value!r} occurs in the corpus")
            continue
        if not q.evidence:
            problems.append(f"{tag} no evidence")
            continue
        for ev in q.evidence:
            if not ev.start <= ev.value_start < ev.value_end <= ev.end:
                problems.append(f"{tag} value span outside evidence line")
        if q.reference.kind in ("text", "number"):
            last = q.evidence[-1]
            if text[last.doc_id][last.value_start : last.value_end] != q.reference.text:
                problems.append(f"{tag} reference does not match the evidence text")
        if q.reference.kind == "choice" and q.reference.text not in q.reference.options:
            problems.append(f"{tag} choice answer is not one of the options")
        for s in strategies:
            groups = q.supporting_chunk_ids.get(s)
            if groups is None or len(groups) != len(q.evidence):
                problems.append(f"{tag} missing supporting chunks for {s}")
                continue
            for ev, group in zip(q.evidence, groups, strict=True):
                if not group:
                    problems.append(f"{tag} empty supporting group for {s}")
                if any(not ev.overlaps(chunks[s][cid]) for cid in group):
                    problems.append(f"{tag} supporting chunk does not overlap evidence ({s})")
        for pid in q.distractor_doc_ids:
            doc = planted_by_id.get(pid)
            if doc is None:
                problems.append(f"{tag} planted doc {pid} missing")
            elif contains_phrase(doc.text, q.reference.text):
                problems.append(f"{tag} planted doc contains the gold answer")
    return problems

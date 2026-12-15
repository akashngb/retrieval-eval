from __future__ import annotations

from collections import Counter

from conftest import SMALL

from retrieval_eval.generate import TemplateGenerator
from retrieval_eval.pipeline import load_corpus, load_dataset
from retrieval_eval.schema import CATEGORIES
from retrieval_eval.text import contains_phrase, normalize


def test_every_category_is_generated(workspace) -> None:  # type: ignore[no-untyped-def]
    questions, planted, manifest = load_dataset(workspace / "dataset")
    counts = Counter(q.category for q in questions)
    assert set(counts) == set(CATEGORIES)
    assert counts["adversarial"] == len(planted)
    assert manifest["n_questions"] == len(questions)
    assert len({q.qid for q in questions}) == len(questions)
    assert len({normalize(q.question) for q in questions}) == len(questions)


def test_answers_occur_in_their_evidence(workspace) -> None:  # type: ignore[no-untyped-def]
    docs, _, _ = load_corpus(workspace / "corpus")
    text = {d.doc_id: d.text for d in docs}
    questions, _, _ = load_dataset(workspace / "dataset")
    for q in questions:
        if q.category == "unanswerable":
            assert not q.evidence and q.reference.kind == "refusal"
            continue
        assert q.evidence
        for ev in q.evidence:
            line = text[ev.doc_id][ev.start : ev.end]
            assert ev.start <= ev.value_start < ev.value_end <= ev.end
            assert "\n" not in line
        if q.reference.kind in ("text", "number"):
            last = q.evidence[-1]
            assert text[last.doc_id][last.value_start : last.value_end] == q.reference.text


def test_supporting_chunks_contain_the_value(workspace) -> None:  # type: ignore[no-untyped-def]
    from retrieval_eval.pipeline import load_all_chunks

    questions, _, _ = load_dataset(workspace / "dataset")
    for strategy in ("fixed", "sentence", "heading"):
        chunks = {
            c.chunk_id: c
            for c in load_all_chunks(workspace / "corpus", workspace / "dataset", strategy)
        }
        for q in questions:
            groups = q.support_for(strategy)
            assert len(groups) == len(q.evidence)
            for ev, group in zip(q.evidence, groups, strict=True):
                assert group, (q.qid, strategy)
                for cid in group:
                    assert ev.supported_by(chunks[cid])


def test_unanswerable_values_are_absent_from_corpus(workspace) -> None:  # type: ignore[no-untyped-def]
    docs, _, _ = load_corpus(workspace / "corpus")
    questions, planted, _ = load_dataset(workspace / "dataset")
    titles = {d.title for d in docs}
    for q in questions:
        if q.category != "unanswerable":
            continue
        assert q.meta["country"] not in titles
        value = q.meta["true_value_outside_corpus"]
        assert not any(contains_phrase(d.text, value) for d in docs + planted)


def test_planted_docs_are_near_misses_without_the_gold_answer(workspace) -> None:  # type: ignore[no-untyped-def]
    questions, planted, _ = load_dataset(workspace / "dataset")
    by_id = {d.doc_id: d for d in planted}
    for q in questions:
        if q.category != "adversarial":
            assert not q.distractor_doc_ids
            continue
        (pid,) = q.distractor_doc_ids
        doc = by_id[pid]
        assert doc.metadata["planted"] is True
        target = q.meta["country"].removeprefix("The ")
        assert doc.title.endswith(target) and doc.title != target
        assert not contains_phrase(doc.text, q.reference.text)
        assert not contains_phrase(doc.text, doc.metadata["value_from"])


def test_adversarial_and_main_pools_are_disjoint(workspace) -> None:  # type: ignore[no-untyped-def]
    questions, _, _ = load_dataset(workspace / "dataset")
    adv = {q.meta["country"] for q in questions if q.category == "adversarial"}
    main = {q.meta.get("country") for q in questions if q.category in ("single_hop", "multi_hop")}
    main |= {c for q in questions if "values" in q.meta for c in q.meta["values"]}
    assert not adv & main


def test_generation_is_deterministic(workspace) -> None:  # type: ignore[no-untyped-def]
    docs, holdout, _ = load_corpus(workspace / "corpus")
    a = TemplateGenerator(SMALL).generate(docs, holdout)
    b = TemplateGenerator(SMALL).generate(docs, holdout)
    assert [q.to_dict() for q in a.questions] == [q.to_dict() for q in b.questions]
    assert a.planted_docs == b.planted_docs


def test_paraphrasing_generator_keeps_labels(workspace) -> None:  # type: ignore[no-untyped-def]
    from retrieval_eval.generate import ParaphrasingGenerator

    class Echo:
        def complete(self, prompt: str) -> str:
            q = prompt.rsplit("Question: ", 1)[1]
            return "Please tell me: " + q if "France" in q else "nothing useful"

    docs, holdout, _ = load_corpus(workspace / "corpus")
    base = TemplateGenerator(SMALL).generate(docs, holdout)
    out = ParaphrasingGenerator(TemplateGenerator(SMALL), Echo()).generate(docs, holdout)
    for a, b in zip(base.questions, out.questions, strict=True):
        assert a.reference == b.reference and a.evidence == b.evidence
        if "France" in a.question and a.question.endswith("?"):
            assert b.question.startswith("Please tell me: ")
        else:
            assert b.question == a.question

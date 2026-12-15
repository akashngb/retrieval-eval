from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from retrieval_eval.schema import Answer, Evidence, Prediction, Question, ReferenceAnswer, Retrieved
from retrieval_eval.scoring import (
    aggregate,
    bootstrap_gap,
    grade_answer,
    score_question,
    token_f1,
)

TEXT = ReferenceAnswer("Mont Blanc", "text", aliases=("Mont Blanc 4,810",))
NUM = ReferenceAnswer("68,512,806", "number")
CHOICE = ReferenceAnswer("France", "choice", options=("France", "Samoa"))
REFUSAL = ReferenceAnswer("", "refusal")


@pytest.mark.parametrize(
    ("ref", "answer", "refused", "expected"),
    [
        (TEXT, "Mont Blanc", False, 1.0),
        (TEXT, "mont-blanc", False, 1.0),
        (TEXT, "Mont Blanc 4,810", False, 1.0),
        (TEXT, "Blanc", False, 0.5),
        (TEXT, "Everest", False, 0.0),
        (TEXT, "", True, 0.0),
        (NUM, "68,512,806", False, 1.0),
        (NUM, "about 68.6 million", False, 0.0),  # first number is 68.6
        (NUM, "68,700,000", False, 1.0),  # 0.27 % off
        (NUM, "70,000,000", False, 0.5),  # 2.2 % off
        (NUM, "80,000,000", False, 0.0),
        (CHOICE, "France", False, 1.0),
        (CHOICE, "France or Samoa", False, 0.0),
        (CHOICE, "Samoa", False, 0.0),
        (REFUSAL, "anything", True, 1.0),
        (REFUSAL, "Paris", False, 0.0),
    ],
)
def test_grade_answer(ref: ReferenceAnswer, answer: str, refused: bool, expected: float) -> None:
    assert grade_answer(ref, answer, refused) == expected


@given(st.text(max_size=30), st.text(max_size=30))
def test_token_f1_bounds(a: str, b: str) -> None:
    assert 0.0 <= token_f1(a, b) <= 1.0


def _q(
    category: str = "single_hop", groups: tuple[tuple[str, ...], ...] = (("g1", "g2"),)
) -> Question:
    ev = tuple(Evidence("d", 0, 10, 2, 5) for _ in groups)
    return Question(
        qid="q1",
        category=category,  # type: ignore[arg-type]
        template="t",
        question="?",
        reference=NUM if category != "unanswerable" else REFUSAL,
        evidence=ev if category != "unanswerable" else (),
        supporting_chunk_ids={"heading": groups} if category != "unanswerable" else {},
        distractor_doc_ids=("planted-000",) if category == "adversarial" else (),
    )


def _p(
    ranked: list[str], answer: str = "68,512,806", refused: bool = False, cites=("g1",)
) -> Prediction:  # type: ignore[no-untyped-def]
    return Prediction(
        "q1", tuple(Retrieved(c, 1.0) for c in ranked), Answer(answer, refused, cites)
    )


def test_recall_mrr_counts_each_evidence_span_once() -> None:
    s = score_question(_q(), _p(["x", "g2", "g1"]), "heading")
    assert s.recall == {"1": 0.0, "5": 1.0, "10": 1.0}  # g1/g2 both support one span
    assert s.rr == 0.5


def test_multi_evidence_all_at_k() -> None:
    q = _q(groups=(("a",), ("b",)))
    s = score_question(q, _p(["a", "x", "y", "z", "w", "b"], cites=("a", "b")), "heading")
    assert s.recall["5"] == 0.5 and s.all_found["5"] == 0.0
    assert s.recall["10"] == 1.0 and s.all_found["10"] == 1.0
    assert s.attribution == 1.0


def test_attribution_requires_gold_chunk_and_correct_answer() -> None:
    assert score_question(_q(), _p(["g1"], cites=("g1", "x")), "heading").attribution == 0.5
    wrong = score_question(_q(), _p(["g1"], answer="5", cites=("g1",)), "heading")
    assert wrong.attribution == 0.0
    refused = score_question(_q(), _p(["g1"], refused=True, cites=()), "heading")
    assert refused.attribution is None and refused.correctness == 0.0


def test_distractor_win() -> None:
    q = _q("adversarial")
    assert score_question(q, _p(["planted-000#h-0", "g1"]), "heading").distractor_win == 1.0
    assert score_question(q, _p(["g1", "planted-000#h-0"]), "heading").distractor_win == 0.0
    assert score_question(q, _p(["x"]), "heading").distractor_win == 0.0


def test_unanswerable_scores_refusal_only() -> None:
    s = score_question(_q("unanswerable"), _p(["x"], refused=True, cites=()), "heading")
    assert s.correctness == 1.0 and s.recall["10"] == 0.0
    agg = aggregate([s])
    assert agg["unanswerable"]["refusal_rate"] == 1.0
    assert "recall@5" not in agg["unanswerable"]


def test_bootstrap_gap_is_seeded_and_brackets_point() -> None:
    a, b = [1.0] * 30 + [0.0] * 10, [1.0] * 10 + [0.0] * 30
    g1, g2 = bootstrap_gap(a, b, seed=1), bootstrap_gap(a, b, seed=1)
    assert g1 == g2
    assert g1["gap"] == pytest.approx(0.5)
    assert g1["ci_low"] <= g1["gap"] <= g1["ci_high"]

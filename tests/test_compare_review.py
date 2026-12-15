from __future__ import annotations

import pytest

from retrieval_eval.compare import diff_markdown, diff_scores
from retrieval_eval.review import cohen_kappa
from retrieval_eval.scoring import QuestionScore


def _s(qid: str, cat: str, passed: bool) -> QuestionScore:
    c = 1.0 if passed else 0.0
    return QuestionScore(
        qid,
        cat,
        "t",
        c,
        passed,
        False,
        {"1": c, "5": c, "10": c},
        {"1": c, "5": c, "10": c},
        c,
        None,
        0,
        None,
    )


def test_transitions_per_category() -> None:
    base = [
        _s("a", "single_hop", True),
        _s("b", "single_hop", False),
        _s("c", "adversarial", True),
        _s("d", "adversarial", False),
    ]
    cand = [
        _s("a", "single_hop", False),
        _s("b", "single_hop", True),
        _s("c", "adversarial", True),
        _s("d", "adversarial", False),
    ]
    d = diff_scores(base, cand, base_answers={"a": "Paris"}, cand_answers={"a": "Lyon"})
    assert d.transitions["single_hop"] == {
        "pass->fail": 1,
        "fail->pass": 1,
        "pass->pass": 0,
        "fail->fail": 0,
    }
    assert d.transitions["all"]["pass->pass"] == 1 and d.transitions["all"]["fail->fail"] == 1
    assert [r["qid"] for r in d.regressions] == ["a"] and [r["qid"] for r in d.fixes] == ["b"]
    assert d.metric_deltas["single_hop"]["correctness"] == 0.0
    md = diff_markdown(d)
    assert "| `a` | single_hop | Paris | Lyon |" in md


def test_mismatched_question_sets_are_rejected() -> None:
    with pytest.raises(ValueError):
        diff_scores([_s("a", "single_hop", True)], [_s("b", "single_hop", True)])


def test_cohen_kappa() -> None:
    assert cohen_kappa([True, False, True, False], [True, False, True, False]) == 1.0
    assert cohen_kappa([True, True, False, False], [True, False, True, False]) == pytest.approx(0.0)
    assert cohen_kappa([True, True], [True, True]) == 1.0

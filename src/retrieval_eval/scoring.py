"""Deterministic scorers. No model judge is used anywhere in this module.

Per question:
  recall@k      fraction of gold evidence spans with a supporting chunk in the top k
  all@k         1 if every evidence span is covered in the top k
  rr            reciprocal rank of the first supporting chunk (0 beyond the cutoff)
  correctness   graded score in {0, 0.5, 1} (see ``grade_answer``)
  attribution   supported citations / citations, for answered questions with citations
  refused       whether the system refused
  distractor_win  adversarial only: a planted chunk ranks above every gold chunk
"""

from __future__ import annotations

import random
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from typing import Any

from retrieval_eval.fields import parse_number
from retrieval_eval.schema import CATEGORIES, Prediction, Question, ReferenceAnswer
from retrieval_eval.text import contains_phrase, normalize

KS = (1, 5, 10)
NUMBER_FULL = 0.005  # relative error for full credit
NUMBER_PARTIAL = 0.05  # relative error for half credit


def token_f1(pred: str, ref: str) -> float:
    p, r = normalize(pred).split(), normalize(ref).split()
    if not p or not r:
        return 0.0
    common = sum(min(p.count(t), r.count(t)) for t in set(p))
    if common == 0:
        return 0.0
    precision, recall = common / len(p), common / len(r)
    return 2 * precision * recall / (precision + recall)


def grade_answer(ref: ReferenceAnswer, answer: str, refused: bool) -> float:
    """Graded correctness in {0, 0.5, 1}.

    text:    exact normalised match with the reference or an alias = 1; token F1 >= 0.5 = 0.5
    number:  relative error <= 0.5 % = 1; <= 5 % = 0.5 (first number in the answer)
    choice:  names the correct option and not the other one = 1
    refusal: the system refused = 1
    Any refusal on an answerable question scores 0.
    """
    if ref.kind == "refusal":
        return 1.0 if refused else 0.0
    if refused:
        return 0.0
    if ref.kind == "number":
        want = parse_number(ref.text)
        got = parse_number(answer)
        if want is None or got is None:
            return 0.0
        err = abs(got - want) / abs(want) if want else abs(got)
        return 1.0 if err <= NUMBER_FULL else 0.5 if err <= NUMBER_PARTIAL else 0.0
    if ref.kind == "choice":
        others = [o for o in ref.options if normalize(o) != normalize(ref.text)]
        named_right = contains_phrase(answer, ref.text)
        named_other = any(contains_phrase(answer, o) for o in others)
        return 1.0 if named_right and not named_other else 0.0
    targets = (ref.text, *ref.aliases)
    if any(normalize(answer) == normalize(t) for t in targets):
        return 1.0
    return 0.5 if max(token_f1(answer, t) for t in targets) >= 0.5 else 0.0


@dataclass(frozen=True)
class QuestionScore:
    qid: str
    category: str
    template: str
    correctness: float
    passed: bool
    refused: bool
    recall: dict[str, float]  # "1", "5", "10"
    all_found: dict[str, float]
    rr: float
    attribution: float | None  # None when there is nothing to attribute
    n_citations: int
    distractor_win: float | None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> QuestionScore:
        return cls(**d)


def first_rank(ranked: Sequence[str], targets: set[str]) -> int | None:
    for i, cid in enumerate(ranked, start=1):
        if cid in targets:
            return i
    return None


def score_question(
    q: Question,
    pred: Prediction,
    strategy: str,
    cutoff: int = 10,
) -> QuestionScore:
    ranked = [r.chunk_id for r in pred.retrieved][:cutoff]
    groups = q.support_for(strategy) if q.answerable else ()
    gold = {cid for g in groups for cid in g}

    recall: dict[str, float] = {}
    all_found: dict[str, float] = {}
    for k in KS:
        top = set(ranked[:k])
        covered = [bool(top & set(g)) for g in groups]
        recall[str(k)] = sum(covered) / len(covered) if covered else 0.0
        all_found[str(k)] = 1.0 if covered and all(covered) else 0.0
    rank = first_rank(ranked, gold)
    rr = 1.0 / rank if rank else 0.0

    correctness = grade_answer(q.reference, pred.answer.text, pred.answer.refused)

    attribution: float | None = None
    cites = pred.answer.citations
    if not pred.answer.refused and cites:
        # A citation supports the answer when it is gold evidence for this question
        # and the answer agrees with that evidence (correctness > 0).
        supported = sum(1 for c in cites if c in gold) if correctness > 0 else 0
        attribution = supported / len(cites)

    distractor_win: float | None = None
    if q.category == "adversarial" and q.distractor_doc_ids:
        planted = set(q.distractor_doc_ids)
        d_rank = next(
            (i for i, cid in enumerate(ranked, 1) if cid.split("#", 1)[0] in planted), None
        )
        distractor_win = 1.0 if d_rank is not None and (rank is None or d_rank < rank) else 0.0

    return QuestionScore(
        qid=q.qid,
        category=q.category,
        template=q.template,
        correctness=correctness,
        passed=correctness == 1.0,
        refused=pred.answer.refused,
        recall=recall,
        all_found=all_found,
        rr=rr,
        attribution=attribution,
        n_citations=len(cites),
        distractor_win=distractor_win,
    )


def score_run(
    questions: Sequence[Question], predictions: Sequence[Prediction], strategy: str
) -> list[QuestionScore]:
    by_qid = {p.qid: p for p in predictions}
    missing = [q.qid for q in questions if q.qid not in by_qid]
    if missing:
        raise ValueError(f"{len(missing)} questions have no prediction, e.g. {missing[:3]}")
    return [score_question(q, by_qid[q.qid], strategy) for q in questions]


def _mean(xs: Sequence[float]) -> float | None:
    return sum(xs) / len(xs) if xs else None


def aggregate(scores: Sequence[QuestionScore]) -> dict[str, Any]:
    """Per-category and overall metrics. Retrieval metrics only over answerable questions."""
    out: dict[str, Any] = {}
    groups: dict[str, list[QuestionScore]] = {c: [] for c in CATEGORIES}
    for s in scores:
        groups.setdefault(s.category, []).append(s)
    groups["all_answerable"] = [s for s in scores if s.category != "unanswerable"]
    for name, group in groups.items():
        if not group:
            continue
        row: dict[str, Any] = {"n": len(group)}
        row["correctness"] = _mean([s.correctness for s in group])
        row["pass_rate"] = _mean([1.0 if s.passed else 0.0 for s in group])
        row["refusal_rate"] = _mean([1.0 if s.refused else 0.0 for s in group])
        if name != "unanswerable":
            for k in KS:
                row[f"recall@{k}"] = _mean([s.recall[str(k)] for s in group])
                row[f"all@{k}"] = _mean([s.all_found[str(k)] for s in group])
            row["mrr@10"] = _mean([s.rr for s in group])
            attributed = [s.attribution for s in group if s.attribution is not None]
            row["attribution_precision"] = _mean(attributed)
            row["n_attributed"] = len(attributed)
        wins = [s.distractor_win for s in group if s.distractor_win is not None]
        if wins:
            row["distractor_win_rate"] = _mean(wins)
        out[name] = row
    return out


def bootstrap_gap(
    a: Sequence[float], b: Sequence[float], seed: int = 0, n_boot: int = 2000
) -> dict[str, float]:
    """Mean(a) - mean(b) with a 95 % percentile bootstrap interval (independent resampling)."""
    if not a or not b:
        raise ValueError("both samples must be non-empty")
    rng = random.Random(seed)
    point = sum(a) / len(a) - sum(b) / len(b)
    diffs = []
    for _ in range(n_boot):
        ra = [a[rng.randrange(len(a))] for _ in a]
        rb = [b[rng.randrange(len(b))] for _ in b]
        diffs.append(sum(ra) / len(ra) - sum(rb) / len(rb))
    diffs.sort()
    return {
        "gap": point,
        "ci_low": diffs[int(0.025 * n_boot)],
        "ci_high": diffs[int(0.975 * n_boot) - 1],
        "n_boot": n_boot,
        "seed": seed,
    }


def bootstrap_mean(xs: Sequence[float], seed: int = 0, n_boot: int = 2000) -> dict[str, float]:
    rng = random.Random(seed)
    means = sorted(sum(xs[rng.randrange(len(xs))] for _ in xs) / len(xs) for _ in range(n_boot))
    return {
        "mean": sum(xs) / len(xs),
        "ci_low": means[int(0.025 * n_boot)],
        "ci_high": means[int(0.975 * n_boot) - 1],
    }

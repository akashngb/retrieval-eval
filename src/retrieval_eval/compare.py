"""Regression mode: per-question pass/fail transitions between two scored runs."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from retrieval_eval.jsonio import read_json, read_jsonl
from retrieval_eval.schema import CATEGORIES, Prediction
from retrieval_eval.scoring import QuestionScore, aggregate

TRANSITIONS = ("pass->fail", "fail->pass", "pass->pass", "fail->fail")


@dataclass
class Diff:
    base_name: str
    candidate_name: str
    transitions: dict[str, dict[str, int]]  # category -> transition -> count
    metric_deltas: dict[str, dict[str, float]]  # category -> metric -> candidate - base
    regressions: list[dict[str, Any]] = field(default_factory=list)
    fixes: list[dict[str, Any]] = field(default_factory=list)


def transition(base: QuestionScore, cand: QuestionScore) -> str:
    return f"{'pass' if base.passed else 'fail'}->{'pass' if cand.passed else 'fail'}"


def diff_scores(
    base: Sequence[QuestionScore],
    cand: Sequence[QuestionScore],
    base_name: str = "base",
    candidate_name: str = "candidate",
    base_answers: dict[str, str] | None = None,
    cand_answers: dict[str, str] | None = None,
) -> Diff:
    b = {s.qid: s for s in base}
    c = {s.qid: s for s in cand}
    if set(b) != set(c):
        raise ValueError("runs cover different question sets; compare runs on the same dataset")
    counts: dict[str, Counter[str]] = {cat: Counter() for cat in (*CATEGORIES, "all")}
    regressions, fixes = [], []
    for qid in sorted(b):
        t = transition(b[qid], c[qid])
        counts[b[qid].category][t] += 1
        counts["all"][t] += 1
        row = {
            "qid": qid,
            "category": b[qid].category,
            "base_answer": (base_answers or {}).get(qid, ""),
            "candidate_answer": (cand_answers or {}).get(qid, ""),
        }
        if t == "pass->fail":
            regressions.append(row)
        elif t == "fail->pass":
            fixes.append(row)
    agg_b, agg_c = aggregate(base), aggregate(cand)
    deltas: dict[str, dict[str, float]] = {}
    for cat, row_b in agg_b.items():
        row_c = agg_c.get(cat, {})
        deltas[cat] = {
            k: row_c[k] - v
            for k, v in row_b.items()
            if k != "n" and isinstance(v, float) and isinstance(row_c.get(k), float)
        }
    return Diff(
        base_name,
        candidate_name,
        {k: {t: v[t] for t in TRANSITIONS} for k, v in counts.items() if sum(v.values())},
        deltas,
        regressions,
        fixes,
    )


def diff_runs(base_dir: Path, cand_dir: Path) -> Diff:
    cfg_b, cfg_c = read_json(base_dir / "config.json"), read_json(cand_dir / "config.json")
    if cfg_b["dataset_questions_sha256"] != cfg_c["dataset_questions_sha256"]:
        raise ValueError("runs were made on different datasets (questions sha256 differs)")
    load = QuestionScore.from_dict
    base = read_jsonl(base_dir / "scores.jsonl", load)
    cand = read_jsonl(cand_dir / "scores.jsonl", load)

    def answers(d: Path) -> dict[str, str]:
        return {
            p.qid: p.answer.text for p in read_jsonl(d / "predictions.jsonl", Prediction.from_dict)
        }

    return diff_scores(
        base, cand, base_dir.name, cand_dir.name, answers(base_dir), answers(cand_dir)
    )


def diff_markdown(diff: Diff, max_rows: int = 25) -> str:
    lines = [
        f"# Regression report: `{diff.base_name}` → `{diff.candidate_name}`",
        "",
        "A question passes when its graded correctness is 1.0.",
        "",
        "## Transitions",
        "",
        "| category | pass→fail | fail→pass | pass→pass | fail→fail |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for cat, row in diff.transitions.items():
        lines.append(f"| {cat} | " + " | ".join(str(row[t]) for t in TRANSITIONS) + " |")
    lines += [
        "",
        "## Metric deltas (candidate − base)",
        "",
        "| category | correctness | recall@5 | mrr@10 | attribution | refusal rate |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for cat, d in diff.metric_deltas.items():
        cells = [
            d.get(k)
            for k in ("correctness", "recall@5", "mrr@10", "attribution_precision", "refusal_rate")
        ]
        lines.append(
            f"| {cat} | " + " | ".join("–" if v is None else f"{v:+.3f}" for v in cells) + " |"
        )
    for title, rows in (
        ("Regressions (pass→fail)", diff.regressions),
        ("Fixes (fail→pass)", diff.fixes),
    ):
        lines += ["", f"## {title}: {len(rows)}", ""]
        if rows:
            lines += [
                "| qid | category | base answer | candidate answer |",
                "| --- | --- | --- | --- |",
            ]
            for r in rows[:max_rows]:
                lines.append(
                    f"| `{r['qid']}` | {r['category']} | {_cell(r['base_answer'])} | "
                    f"{_cell(r['candidate_answer'])} |"
                )
            if len(rows) > max_rows:
                lines.append(f"\n… and {len(rows) - max_rows} more.")
    return "\n".join(lines) + "\n"


def _cell(text: str, limit: int = 60) -> str:
    text = text.replace("|", "\\|").replace("\n", " ")
    return text if len(text) <= limit else text[: limit - 1] + "…"

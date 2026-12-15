"""Markdown and HTML reports for one or more scored runs."""

from __future__ import annotations

import html
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from retrieval_eval.jsonio import read_json, read_jsonl
from retrieval_eval.schema import CATEGORIES
from retrieval_eval.scoring import QuestionScore, bootstrap_gap, bootstrap_mean

COLUMNS = (
    ("n", "n"),
    ("correctness", "correct"),
    ("recall@1", "R@1"),
    ("recall@5", "R@5"),
    ("recall@10", "R@10"),
    ("all@10", "all@10"),
    ("mrr@10", "MRR@10"),
    ("attribution_precision", "attrib. prec."),
    ("refusal_rate", "refusal"),
    ("distractor_win_rate", "distractor win"),
)


@dataclass
class RunResult:
    name: str
    config: dict[str, Any]
    metrics: dict[str, Any]
    scores: list[QuestionScore]

    @classmethod
    def load(cls, run_dir: Path) -> RunResult:
        summary = read_json(run_dir / "summary.json")
        scores = read_jsonl(run_dir / "scores.jsonl", QuestionScore.from_dict)
        return cls(run_dir.name, summary["config"], summary["metrics"], scores)

    def headline(self, seed: int = 0) -> dict[str, Any]:
        """Single-hop minus adversarial correctness, and refusal rate on unanswerable."""
        by = {c: [s for s in self.scores if s.category == c] for c in CATEGORIES}
        out: dict[str, Any] = {}
        if by["single_hop"] and by["adversarial"]:
            out["gap"] = bootstrap_gap(
                [s.correctness for s in by["single_hop"]],
                [s.correctness for s in by["adversarial"]],
                seed=seed,
            )
        if by["unanswerable"]:
            out["refusal"] = bootstrap_mean(
                [1.0 if s.refused else 0.0 for s in by["unanswerable"]], seed=seed
            )
        return out


def fmt(value: Any) -> str:
    if value is None:
        return "–"
    if isinstance(value, float):
        return f"{value:.3f}"
    return str(value)


def metrics_table(results: Sequence[RunResult], categories: Sequence[str]) -> list[list[str]]:
    rows = [["run", "category", *(label for _, label in COLUMNS)]]
    for r in results:
        for cat in categories:
            m = r.metrics.get(cat)
            if m is None:
                continue
            rows.append([r.name, cat, *(fmt(m.get(key)) for key, _ in COLUMNS)])
    return rows


def headline_table(results: Sequence[RunResult], seed: int = 0) -> list[list[str]]:
    rows = [
        [
            "run",
            "single-hop correct",
            "adversarial correct",
            "gap (95% CI)",
            "unanswerable refusal (95% CI)",
        ]
    ]
    for r in results:
        h = r.headline(seed)
        g, ref = h.get("gap"), h.get("refusal")
        rows.append(
            [
                r.name,
                fmt(r.metrics.get("single_hop", {}).get("correctness")),
                fmt(r.metrics.get("adversarial", {}).get("correctness")),
                f"{g['gap']:.3f} [{g['ci_low']:.3f}, {g['ci_high']:.3f}]" if g else "–",
                f"{ref['mean']:.3f} [{ref['ci_low']:.3f}, {ref['ci_high']:.3f}]" if ref else "–",
            ]
        )
    return rows


def to_markdown_table(rows: list[list[str]], left: int = 2) -> str:
    """Render rows as a Markdown table; the first `left` columns are left-aligned."""
    head, *body = rows
    align = ["---" if i < left else "---:" for i in range(len(head))]
    out = ["| " + " | ".join(head) + " |", "| " + " | ".join(align) + " |"]
    out += ["| " + " | ".join(r) + " |" for r in body]
    return "\n".join(out)


def markdown_report(results: Sequence[RunResult], seed: int = 0) -> str:
    cats = (*CATEGORIES, "all_answerable")
    parts = [
        "# retrieval-eval report",
        "",
        "## Headline",
        "",
        to_markdown_table(headline_table(results, seed)),
        "",
        f"Confidence intervals: percentile bootstrap, 2,000 resamples, seed {seed}.",
        "",
        "## Metrics by category",
        "",
        to_markdown_table(metrics_table(results, cats)),
        "",
    ]
    return "\n".join(parts)


_CSS = """
:root{--ink:#1b1f24;--muted:#5b6470;--line:#e3e6ea;--bg:#fbfbfc;--accent:#2f5bd3;--bar:#dbe4fb}
*{box-sizing:border-box}body{margin:0;font:15px/1.5 ui-sans-serif,system-ui,-apple-system,
"Segoe UI",sans-serif;color:var(--ink);background:var(--bg)}main{max-width:1180px;margin:0 auto;
padding:48px 24px}h1{font-size:28px;margin:0 0 4px}h2{font-size:18px;margin:40px 0 12px}
p.sub{color:var(--muted);margin:0 0 24px}table{border-collapse:collapse;width:100%;background:#fff;
border:1px solid var(--line);border-radius:8px;overflow:hidden;font-variant-numeric:tabular-nums}
th,td{padding:8px 10px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}
th{background:#f3f5f8;font-weight:600;color:var(--muted);font-size:13px}
td:first-child,td:nth-child(2),th:first-child,th:nth-child(2){text-align:left}
tr:last-child td{border-bottom:0}td.v{background:linear-gradient(90deg,var(--bar) var(--p),
transparent var(--p))}
"""


def _html_table(rows: list[list[str]], bars: bool = False) -> str:
    head, *body = rows
    out = [
        "<table><thead><tr>",
        *(f"<th>{html.escape(h)}</th>" for h in head),
        "</tr></thead><tbody>",
    ]
    for r in body:
        out.append("<tr>")
        for i, cell in enumerate(r):
            pct = ""
            if bars and i >= 3:
                try:
                    v = float(cell)
                    if 0.0 <= v <= 1.0:
                        pct = f' class="v" style="--p:{v * 100:.1f}%"'
                except ValueError:
                    pass
            out.append(f"<td{pct}>{html.escape(cell)}</td>")
        out.append("</tr>")
    out.append("</tbody></table>")
    return "".join(out)


def html_report(results: Sequence[RunResult], seed: int = 0, title: str = "retrieval-eval") -> str:
    cats = (*CATEGORIES, "all_answerable")
    return (
        "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        f"<title>{html.escape(title)} report</title><style>{_CSS}</style></head><body><main>"
        f"<h1>{html.escape(title)} report</h1>"
        "<p class='sub'>Per-category retrieval and answer metrics. Bars show values in [0, 1].</p>"
        "<h2>Headline</h2>"
        + _html_table(headline_table(results, seed))
        + f"<p class='sub'>Percentile bootstrap, 2,000 resamples, seed {seed}.</p>"
        "<h2>Metrics by category</h2>"
        + _html_table(metrics_table(results, cats), bars=True)
        + "</main></body></html>\n"
    )

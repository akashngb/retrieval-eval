"""Reproduce every number in the README results section.

    python scripts/benchmark.py            # full matrix: 3 chunkers x {bm25, dense, hybrid}
    python scripts/benchmark.py --no-dense  # BM25 only (no model download)

Writes benchmark/results.json, benchmark/results.md, benchmark/report.{md,html},
benchmark/compare_*.md, benchmark/dataset/*, and rewrites the README block between
``<!-- results:start -->`` and ``<!-- results:end -->``.
"""

from __future__ import annotations

import argparse
import contextlib
import platform
import shutil
import sys
import time
from importlib import metadata
from pathlib import Path
from typing import Any

from retrieval_eval.compare import diff_markdown, diff_runs
from retrieval_eval.generate import GenerationConfig
from retrieval_eval.jsonio import read_json, write_json
from retrieval_eval.pipeline import generate_dataset, ingest
from retrieval_eval.report import RunResult, fmt, html_report, markdown_report, to_markdown_table
from retrieval_eval.review import (
    attribution_agreement,
    attribution_sheet,
    item_sheet,
    item_validity,
)
from retrieval_eval.run import RunConfig, execute, score
from retrieval_eval.validate import validate_dataset

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "benchmark"
LABELS = OUT / "hand_labels"

SPLIT_SEED = 7
GEN_SEED = 13
BOOTSTRAP_SEED = 0
REVIEW_SEED = 0
N_CORPUS, N_HOLDOUT = 100, 20
CHUNKERS = ("fixed", "sentence", "heading")
EMBEDDER = "BAAI/bge-small-en-v1.5"
HEADLINE_CHUNKER = "heading"
ATTRIBUTION_RUN = "bm25-heading"  # deterministic run used for the attribution hand labels
COMPARE = ("bm25-heading", "hybrid-heading")


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def versions() -> dict[str, str]:
    out = {"python": platform.python_version()}
    for pkg in ("numpy", "fastembed", "onnxruntime", "retrieval-eval"):
        with contextlib.suppress(metadata.PackageNotFoundError):
            out[pkg] = metadata.version(pkg)
    return out


def build(work: Path, raw_dir: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    log("ingest")
    corpus = ingest(work / "corpus", raw_dir, N_CORPUS, N_HOLDOUT, SPLIT_SEED, CHUNKERS)
    log("generate")
    dataset = generate_dataset(work / "corpus", work / "dataset", GenerationConfig(seed=GEN_SEED))
    problems = validate_dataset(work / "corpus", work / "dataset")
    if problems:
        sys.exit(f"dataset failed validation: {problems[:5]}")
    dst = OUT / "dataset"
    dst.mkdir(parents=True, exist_ok=True)
    for name in ("questions.jsonl", "planted_docs.jsonl", "manifest.json"):
        shutil.copy(work / "dataset" / name, dst / name)
    shutil.copy(work / "corpus" / "manifest.json", dst / "corpus_manifest.json")
    return corpus, dataset


def run_matrix(work: Path, retrievers: tuple[str, ...]) -> list[RunResult]:
    results = []
    for retriever in retrievers:
        for chunker in CHUNKERS:
            name = f"{retriever}-{chunker}"
            log(f"run {name}")
            cfg = RunConfig(chunker=chunker, retriever=retriever, embedder=EMBEDDER)
            execute(work / "corpus", work / "dataset", work / "runs" / name, cfg, work / "cache")
            score(work / "runs" / name, work / "dataset")
            results.append(RunResult.load(work / "runs" / name))
    return results


def hand_labels(work: Path) -> dict[str, Any]:
    out: dict[str, Any] = {}
    items, attrib = LABELS / "items.jsonl", LABELS / "attribution.jsonl"
    corpus, dataset, run = work / "corpus", work / "dataset", work / "runs" / ATTRIBUTION_RUN
    if items.exists():
        out["items"] = item_validity(items, dataset)
    else:
        item_sheet(corpus, dataset, LABELS / "items_sheet.md", items, 10, REVIEW_SEED)
        log(f"wrote item review sheet; fill {items} and re-run")
    if attrib.exists():
        out["attribution"] = attribution_agreement(attrib, dataset, run)
    else:
        attribution_sheet(
            corpus, dataset, run, LABELS / "attribution_sheet.md", attrib, 60, REVIEW_SEED
        )
        log(f"wrote attribution review sheet; fill {attrib} and re-run")
    return out


def blind_spot(r: RunResult) -> int:
    """Answers graded correct whose citations include a non-gold chunk.

    The attribution scorer marks those citations unsupported even when the chunk may
    state the fact, so this counts the cases where it can under-credit.
    """
    return sum(
        1 for s in r.scores if s.correctness > 0 and s.attribution is not None and s.attribution < 1
    )


def results_markdown(
    corpus: dict[str, Any],
    dataset: dict[str, Any],
    results: list[RunResult],
    labels: dict[str, Any],
    command: str,
) -> str:
    stats = dataset["stats"]
    cats = ("single_hop", "multi_hop", "unanswerable", "adversarial")
    sizes = ", ".join(f"{stats.get('category:' + c, 0)} {c.replace('_', '-')}" for c in cats)
    headline_runs = [r for r in results if r.config["chunker"] == HEADLINE_CHUNKER]
    lines = [
        f"Reproduce with `{command}`. Corpus: {corpus['n_documents']} CIA World Factbook country",
        f"profiles ({corpus['n_words']:,} words) at commit `{corpus['commit'][:7]}`; "
        f"{len(corpus['holdout_countries'])} holdout countries for unanswerable questions.",
        f"Dataset: {dataset['n_questions']} questions ({sizes}), "
        f"{dataset['n_planted_docs']} planted near-miss documents.",
        f"Seeds: split {SPLIT_SEED}, generation {GEN_SEED}, bootstrap {BOOTSTRAP_SEED}. "
        "Answerer: extractive baseline, top 5 chunks.",
        "",
        f"**Headline (chunker = {HEADLINE_CHUNKER}).** Gap = single-hop correctness minus "
        "adversarial-distractor correctness; 95 % percentile-bootstrap intervals.",
        "",
    ]
    rows = [
        [
            "retriever",
            "single-hop",
            "adversarial",
            "gap [95% CI]",
            "distractor wins",
            "unanswerable refusal [95% CI]",
            "false refusal (answerable)",
        ]
    ]
    for r in headline_runs:
        h = r.headline(BOOTSTRAP_SEED)
        g, ref = h["gap"], h["refusal"]
        rows.append(
            [
                r.config["retriever"],
                fmt(r.metrics["single_hop"]["correctness"]),
                fmt(r.metrics["adversarial"]["correctness"]),
                f"{g['gap']:.3f} [{g['ci_low']:.3f}, {g['ci_high']:.3f}]",
                fmt(r.metrics["adversarial"].get("distractor_win_rate")),
                f"{ref['mean']:.3f} [{ref['ci_low']:.3f}, {ref['ci_high']:.3f}]",
                fmt(r.metrics["all_answerable"]["refusal_rate"]),
            ]
        )
    lines += [to_markdown_table(rows, left=1), ""]

    lines += ["**Retrieval and answers by category** (all runs):", ""]
    rows = [
        ["run", "category", "R@1", "R@5", "R@10", "all@10", "MRR@10", "correct", "attrib. prec."]
    ]
    for r in results:
        for cat in ("single_hop", "multi_hop", "adversarial"):
            m = r.metrics[cat]
            rows.append(
                [r.name, cat]
                + [
                    fmt(m.get(k))
                    for k in (
                        "recall@1",
                        "recall@5",
                        "recall@10",
                        "all@10",
                        "mrr@10",
                        "correctness",
                        "attribution_precision",
                    )
                ]
            )
    lines += [to_markdown_table(rows), ""]

    if "items" in labels:
        it = labels["items"]
        lines.append(
            f"**Item validity (hand-checked sample):** {it['n_labelled']} items, "
            f"{it['valid_rate']:.0%} judged valid."
        )
    if "attribution" in labels:
        at = labels["attribution"]
        lines.append(
            f"**Attribution scorer vs hand labels** ({at['n']} citations from "
            f"`{ATTRIBUTION_RUN}`): "
            f"accuracy {at['accuracy']:.3f}, Cohen's κ {at['cohen_kappa']:.3f}. "
            "Correct answers citing a non-gold chunk (where the scorer may under-credit): "
            + ", ".join(f"{r.name} {blind_spot(r)}" for r in headline_runs)
            + "."
        )
    return "\n".join(lines) + "\n"


def update_readme(block: str) -> None:
    readme = ROOT / "README.md"
    text = readme.read_text("utf-8")
    start, end = "<!-- results:start -->", "<!-- results:end -->"
    if start not in text or end not in text:
        log("README has no results markers; skipped")
        return
    head, rest = text.split(start, 1)
    _, tail = rest.split(end, 1)
    readme.write_text(f"{head}{start}\n{block}{end}{tail}", "utf-8")
    log("README results block updated")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--work", type=Path, default=ROOT / "work" / "bench")
    ap.add_argument("--raw-dir", type=Path, default=ROOT / "work" / "raw")
    ap.add_argument("--no-dense", action="store_true", help="BM25 only")
    ap.add_argument("--no-readme", action="store_true")
    a = ap.parse_args()

    t0 = time.time()
    corpus, dataset = build(a.work, a.raw_dir)
    retrievers = ("bm25",) if a.no_dense else ("bm25", "dense", "hybrid")
    results = run_matrix(a.work, retrievers)
    labels = hand_labels(a.work)

    OUT.mkdir(exist_ok=True)
    (OUT / "report.md").write_text(markdown_report(results, BOOTSTRAP_SEED), "utf-8")
    (OUT / "report.html").write_text(html_report(results, BOOTSTRAP_SEED), "utf-8")
    if not a.no_dense:
        diff = diff_runs(a.work / "runs" / COMPARE[0], a.work / "runs" / COMPARE[1])
        (OUT / f"compare_{COMPARE[0]}_vs_{COMPARE[1]}.md").write_text(diff_markdown(diff), "utf-8")

    command = "python scripts/benchmark.py" + (" --no-dense" if a.no_dense else "")
    block = results_markdown(corpus, dataset, results, labels, command)
    (OUT / "results.md").write_text(block, "utf-8")
    write_json(
        OUT / "results.json",
        {
            "command": command,
            "seeds": {
                "split": SPLIT_SEED,
                "generation": GEN_SEED,
                "bootstrap": BOOTSTRAP_SEED,
                "review": REVIEW_SEED,
            },
            "corpus": {k: v for k, v in corpus.items() if k != "docs_sha256"},
            "dataset": dataset,
            "runs": {
                r.name: {
                    "config": read_json(a.work / "runs" / r.name / "config.json"),
                    "metrics": r.metrics,
                    "headline": r.headline(BOOTSTRAP_SEED),
                    "correct_but_non_gold_citation": blind_spot(r),
                }
                for r in results
            },
            "hand_labels": labels,
            "environment": versions(),
            "wall_clock_seconds": round(time.time() - t0, 1),
        },
    )
    if not a.no_readme and not a.no_dense:
        update_readme(block)
    log(f"done in {time.time() - t0:.0f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())

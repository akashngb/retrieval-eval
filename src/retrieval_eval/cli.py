"""Command line interface: ``reval ingest | generate | validate | run | score | compare``."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from retrieval_eval.generate import GenerationConfig, ParaphrasingGenerator, TemplateGenerator


def _print(obj: object) -> None:
    print(json.dumps(obj, indent=2, sort_keys=True, default=str))


def cmd_ingest(a: argparse.Namespace) -> int:
    from retrieval_eval.pipeline import ingest

    manifest = ingest(
        a.out,
        raw_dir=a.raw_dir,
        n_corpus=a.n_corpus,
        n_holdout=a.n_holdout,
        seed=a.seed,
        chunkers=a.chunkers.split(","),
        max_words=a.max_words,
        overlap=a.overlap,
        codes=a.codes.split(",") if a.codes else None,
    )
    keys = ("n_documents", "n_words", "n_chunks", "split_seed", "commit")
    _print({k: manifest[k] for k in keys})
    return 0


def cmd_generate(a: argparse.Namespace) -> int:
    from retrieval_eval.pipeline import generate_dataset

    cfg = GenerationConfig(
        seed=a.seed,
        n_single_hop=a.n_single_hop,
        n_multi_hop=a.n_multi_hop,
        n_unanswerable=a.n_unanswerable,
        n_adversarial=a.n_adversarial,
    )
    generator = None
    if a.paraphrase_model:
        from retrieval_eval.models import OpenAICompatibleModel

        model = OpenAICompatibleModel(a.paraphrase_model, base_url=a.model_url)
        generator = ParaphrasingGenerator(TemplateGenerator(cfg), model)
    manifest = generate_dataset(a.corpus, a.out, cfg, generator)
    _print({k: manifest[k] for k in ("n_questions", "n_planted_docs", "stats")})
    return 0


def cmd_validate(a: argparse.Namespace) -> int:
    """Re-run the automatic checks on a dataset on disk; exit 1 on any failure."""
    from retrieval_eval.validate import validate_dataset

    problems = validate_dataset(a.corpus, a.dataset)
    _print({"problems": problems, "ok": not problems})
    return 1 if problems else 0


def cmd_review_sample(a: argparse.Namespace) -> int:
    from retrieval_eval.review import attribution_sheet, item_sheet

    if a.run:
        n = attribution_sheet(a.corpus, a.dataset, a.run, a.out, a.labels, a.n, a.seed)
    else:
        n = item_sheet(a.corpus, a.dataset, a.out, a.labels, a.n, a.seed)
    print(f"wrote {n} items to {a.out} and a label template to {a.labels}")
    return 0


def cmd_run(a: argparse.Namespace) -> int:
    from retrieval_eval.run import RunConfig, execute, score

    cfg = RunConfig(
        chunker=a.chunker, retriever=a.retriever, embedder=a.embedder, k=a.k, top_n=a.top_n
    )
    answerer = None
    if a.answerer == "llm":
        from retrieval_eval.answer import LLMAnswerer
        from retrieval_eval.models import OpenAICompatibleModel

        answerer = LLMAnswerer(OpenAICompatibleModel(a.model, base_url=a.model_url), a.top_n)
    config = execute(a.corpus, a.dataset, a.out, cfg, cache_dir=a.cache, answerer=answerer)
    if not a.no_score:
        score(a.out, a.dataset)
    _print(config)
    return 0


def cmd_score(a: argparse.Namespace) -> int:
    from retrieval_eval.run import score

    summary = score(a.run, a.dataset)
    _print(summary["metrics"])
    return 0


def cmd_compare(a: argparse.Namespace) -> int:
    from retrieval_eval.compare import diff_markdown, diff_runs

    diff = diff_runs(a.base, a.candidate)
    md = diff_markdown(diff)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(md, "utf-8")
        print(f"wrote {a.out}")
    else:
        print(md)
    return 1 if a.fail_on_regression and diff.regressions else 0


def cmd_report(a: argparse.Namespace) -> int:
    from retrieval_eval.report import RunResult, html_report, markdown_report

    results = [RunResult.load(r) for r in a.runs]
    text = (
        html_report(results, a.seed)
        if a.out.suffix == ".html"
        else markdown_report(results, a.seed)
    )
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(text, "utf-8")
    print(f"wrote {a.out}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="reval", description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("ingest", help="download, render, split and chunk the corpus")
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--raw-dir", type=Path, default=Path("work/raw"), help="download cache")
    s.add_argument("--n-corpus", type=int, default=100)
    s.add_argument("--n-holdout", type=int, default=20)
    s.add_argument("--seed", type=int, default=7)
    s.add_argument("--chunkers", default="fixed,sentence,heading")
    s.add_argument("--max-words", type=int, default=128)
    s.add_argument("--overlap", type=int, default=32)
    s.add_argument("--codes", default="", help="comma-separated country codes (subset)")
    s.set_defaults(func=cmd_ingest)

    s = sub.add_parser("generate", help="generate the graded question set")
    s.add_argument("--corpus", type=Path, required=True)
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--seed", type=int, default=13)
    s.add_argument("--n-single-hop", type=int, default=150)
    s.add_argument("--n-multi-hop", type=int, default=150)
    s.add_argument("--n-unanswerable", type=int, default=100)
    s.add_argument("--n-adversarial", type=int, default=150)
    s.add_argument("--paraphrase-model", default="", help="model name on a local server")
    s.add_argument("--model-url", default="http://localhost:8080/v1")
    s.set_defaults(func=cmd_generate)

    s = sub.add_parser("validate", help="re-run automatic item checks")
    s.add_argument("--corpus", type=Path, required=True)
    s.add_argument("--dataset", type=Path, required=True)
    s.set_defaults(func=cmd_validate)

    s = sub.add_parser("review-sample", help="write a hand-review sheet and label template")
    s.add_argument("--corpus", type=Path, required=True)
    s.add_argument("--dataset", type=Path, required=True)
    s.add_argument("--run", type=Path, help="sample citations from this run instead of items")
    s.add_argument("--n", type=int, default=10, help="items per category, or citations")
    s.add_argument("--seed", type=int, default=0)
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--labels", type=Path, required=True)
    s.set_defaults(func=cmd_review_sample)

    s = sub.add_parser("run", help="retrieve and answer every question, then score")
    s.add_argument("--corpus", type=Path, required=True)
    s.add_argument("--dataset", type=Path, required=True)
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--chunker", default="heading", choices=["fixed", "sentence", "heading"])
    s.add_argument("--retriever", default="bm25", choices=["bm25", "dense", "hybrid"])
    s.add_argument("--embedder", default="BAAI/bge-small-en-v1.5")
    s.add_argument("--answerer", default="extractive", choices=["extractive", "llm"])
    s.add_argument("--model", default="", help="model name for --answerer llm")
    s.add_argument("--model-url", default="http://localhost:8080/v1")
    s.add_argument("--k", type=int, default=10)
    s.add_argument("--top-n", type=int, default=5)
    s.add_argument("--cache", type=Path, default=Path("work/cache"))
    s.add_argument("--no-score", action="store_true")
    s.set_defaults(func=cmd_run)

    s = sub.add_parser("score", help="score a run's predictions")
    s.add_argument("--run", type=Path, required=True)
    s.add_argument("--dataset", type=Path, required=True)
    s.set_defaults(func=cmd_score)

    s = sub.add_parser("compare", help="per-question transitions between two runs")
    s.add_argument("--base", type=Path, required=True)
    s.add_argument("--candidate", type=Path, required=True)
    s.add_argument("--out", type=Path)
    s.add_argument("--fail-on-regression", action="store_true", help="exit 1 if any pass->fail")
    s.set_defaults(func=cmd_compare)

    s = sub.add_parser("report", help="Markdown (.md) or HTML (.html) report for runs")
    s.add_argument("--runs", type=Path, nargs="+", required=True)
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--seed", type=int, default=0, help="bootstrap seed")
    s.set_defaults(func=cmd_report)
    return p


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    result: int = args.func(args)
    return result


if __name__ == "__main__":
    sys.exit(main())

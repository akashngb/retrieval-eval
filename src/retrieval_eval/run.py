"""Execute one configuration (chunker x retriever x answerer) over a dataset."""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from retrieval_eval.answer import Answerer, ExtractiveAnswerer
from retrieval_eval.jsonio import read_json, read_jsonl, write_json, write_jsonl
from retrieval_eval.pipeline import load_all_chunks, load_dataset
from retrieval_eval.retrieval import (
    BM25Retriever,
    DenseRetriever,
    Embedder,
    FastEmbedEmbedder,
    HashingEmbedder,
    HybridRetriever,
    Retriever,
    search_all,
)
from retrieval_eval.schema import Prediction
from retrieval_eval.scoring import QuestionScore, aggregate, score_run

RETRIEVERS = ("bm25", "dense", "hybrid")


@dataclass(frozen=True)
class RunConfig:
    chunker: str = "heading"
    retriever: str = "bm25"
    answerer: str = "extractive"
    embedder: str = "BAAI/bge-small-en-v1.5"
    k: int = 10
    top_n: int = 5


def make_embedder(name: str, cache_dir: Path | None) -> Embedder:
    if name == "hashing":
        return HashingEmbedder()
    return FastEmbedEmbedder(name, cache_dir=cache_dir / "models" if cache_dir else None)


def make_retriever(cfg: RunConfig, cache_dir: Path | None) -> Retriever:
    if cfg.retriever == "bm25":
        return BM25Retriever()
    if cfg.retriever == "dense":
        return DenseRetriever(make_embedder(cfg.embedder, cache_dir), cache_dir)
    if cfg.retriever == "hybrid":
        dense = DenseRetriever(make_embedder(cfg.embedder, cache_dir), cache_dir)
        return HybridRetriever([BM25Retriever(), dense])
    raise ValueError(f"unknown retriever {cfg.retriever!r}; choose from {RETRIEVERS}")


def execute(
    corpus_dir: Path,
    dataset_dir: Path,
    out_dir: Path,
    cfg: RunConfig,
    cache_dir: Path | None = None,
    answerer: Answerer | None = None,
) -> dict[str, Any]:
    questions, _, ds_manifest = load_dataset(dataset_dir)
    chunks = load_all_chunks(corpus_dir, dataset_dir, cfg.chunker)
    by_id = {c.chunk_id: c for c in chunks}

    t0 = time.perf_counter()
    retriever = make_retriever(cfg, cache_dir)
    retriever.index(chunks)
    t_index = time.perf_counter() - t0

    t0 = time.perf_counter()
    rankings = search_all(retriever, [q.question for q in questions], cfg.k)
    t_search = time.perf_counter() - t0

    reader = answerer or ExtractiveAnswerer(top_n=cfg.top_n)
    preds = []
    for q, ranked in zip(questions, rankings, strict=True):
        ans = reader.answer(q.question, [by_id[r.chunk_id] for r in ranked])
        preds.append(Prediction(q.qid, tuple(ranked), ans))

    write_jsonl(out_dir / "predictions.jsonl", (p.to_dict() for p in preds))
    config = {
        **cfg.__dict__,
        "answerer": reader.name,
        "dataset_questions_sha256": ds_manifest["questions_sha256"],
        "n_questions": len(questions),
        "n_chunks": len(chunks),
        "timing_seconds": {"index": round(t_index, 2), "search": round(t_search, 2)},
    }
    write_json(out_dir / "config.json", config)
    return config


def score(run_dir: Path, dataset_dir: Path) -> dict[str, Any]:
    questions, _, _ = load_dataset(dataset_dir)
    config = read_json(run_dir / "config.json")
    preds = read_jsonl(run_dir / "predictions.jsonl", Prediction.from_dict)
    scores = score_run(questions, preds, config["chunker"])
    write_jsonl(run_dir / "scores.jsonl", (s.to_dict() for s in scores))
    summary = {"config": config, "metrics": aggregate(scores)}
    write_json(run_dir / "summary.json", summary)
    return summary


def load_scores(run_dir: Path) -> list[QuestionScore]:
    return read_jsonl(run_dir / "scores.jsonl", QuestionScore.from_dict)

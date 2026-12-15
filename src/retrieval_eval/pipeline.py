"""Workspace layout and the ingest / generate steps.

corpus/   docs.jsonl  holdout.jsonl  chunks/<strategy>.jsonl  manifest.json
dataset/  questions.jsonl  planted_docs.jsonl  planted_chunks/<strategy>.jsonl  manifest.json
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path
from typing import Any

from retrieval_eval.chunking import Chunker, make_chunker
from retrieval_eval.factbook import (
    COUNTRIES,
    FACTBOOK_COMMIT,
    load_documents,
    split_countries,
)
from retrieval_eval.generate import (
    GenerationConfig,
    QuestionGenerator,
    TemplateGenerator,
    attach_supporting_chunks,
    chunk_documents,
)
from retrieval_eval.jsonio import read_json, read_jsonl, sha256_file, write_json, write_jsonl
from retrieval_eval.schema import Chunk, Document, Question

DEFAULT_CHUNKERS = ("fixed", "sentence", "heading")


def chunkers_from_manifest(manifest: dict[str, Any]) -> list[Chunker]:
    out = []
    for cfg in manifest["chunkers"]:
        out.append(
            make_chunker(
                str(cfg["name"]),
                max_words=int(cfg.get("max_words", cfg.get("size", 128))),
                overlap=int(cfg.get("overlap", 0)),
            )
        )
    return out


def ingest(
    out_dir: Path,
    raw_dir: Path,
    n_corpus: int = 100,
    n_holdout: int = 20,
    seed: int = 7,
    chunkers: Sequence[str] = DEFAULT_CHUNKERS,
    max_words: int = 128,
    overlap: int = 32,
    codes: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Download (or read cached) profiles, render, split, chunk, and write the corpus."""
    countries = COUNTRIES if not codes else tuple(c for c in COUNTRIES if c[1] in set(codes))
    corpus_c, holdout_c = split_countries(countries, n_corpus, n_holdout, seed)
    docs = load_documents(corpus_c, raw_dir)
    holdout = load_documents(holdout_c, raw_dir)
    write_jsonl(out_dir / "docs.jsonl", (d.to_dict() for d in docs))
    write_jsonl(out_dir / "holdout.jsonl", (d.to_dict() for d in holdout))
    chunker_objs = [make_chunker(n, max_words=max_words, overlap=overlap) for n in chunkers]
    counts = {}
    for ch in chunker_objs:
        chunks = ch.chunk_all(docs)
        counts[ch.name] = write_jsonl(
            out_dir / "chunks" / f"{ch.name}.jsonl", (c.to_dict() for c in chunks)
        )
    manifest = {
        "source": "CIA World Factbook via github.com/factbook/factbook.json",
        "commit": FACTBOOK_COMMIT,
        "split_seed": seed,
        "n_documents": len(docs),
        "n_words": sum(len(d.text.split()) for d in docs),
        "corpus_countries": [c[2] for c in corpus_c],
        "holdout_countries": [c[2] for c in holdout_c],
        "chunkers": [ch.config() for ch in chunker_objs],
        "n_chunks": counts,
        "docs_sha256": sha256_file(out_dir / "docs.jsonl"),
    }
    write_json(out_dir / "manifest.json", manifest)
    return manifest


def load_corpus(corpus_dir: Path) -> tuple[list[Document], list[Document], dict[str, Any]]:
    docs = read_jsonl(corpus_dir / "docs.jsonl", Document.from_dict)
    holdout = read_jsonl(corpus_dir / "holdout.jsonl", Document.from_dict)
    return docs, holdout, read_json(corpus_dir / "manifest.json")


def generate_dataset(
    corpus_dir: Path,
    out_dir: Path,
    config: GenerationConfig | None = None,
    generator: QuestionGenerator | None = None,
) -> dict[str, Any]:
    config = config or GenerationConfig()
    docs, holdout, corpus_manifest = load_corpus(corpus_dir)
    gen = generator or TemplateGenerator(config)
    result = gen.generate(docs, holdout)

    chunkers = chunkers_from_manifest(corpus_manifest)
    planted_chunks = chunk_documents(result.planted_docs, chunkers)
    all_chunks = {
        ch.name: load_chunks(corpus_dir, ch.name) + planted_chunks[ch.name] for ch in chunkers
    }
    questions = attach_supporting_chunks(result.questions, all_chunks)

    write_jsonl(out_dir / "questions.jsonl", (q.to_dict() for q in questions))
    write_jsonl(out_dir / "planted_docs.jsonl", (d.to_dict() for d in result.planted_docs))
    for name, chunks in planted_chunks.items():
        write_jsonl(out_dir / "planted_chunks" / f"{name}.jsonl", (c.to_dict() for c in chunks))
    manifest = {
        "generator": type(gen).__name__,
        "config": asdict(config),
        "corpus_docs_sha256": corpus_manifest["docs_sha256"],
        "n_questions": len(questions),
        "n_planted_docs": len(result.planted_docs),
        "stats": result.stats,
        "questions_sha256": sha256_file(out_dir / "questions.jsonl"),
    }
    write_json(out_dir / "manifest.json", manifest)
    return manifest


def load_chunks(corpus_dir: Path, strategy: str) -> list[Chunk]:
    path = corpus_dir / "chunks" / f"{strategy}.jsonl"
    if not path.exists():
        raise FileNotFoundError(f"no chunks for strategy {strategy!r} at {path}")
    return read_jsonl(path, Chunk.from_dict)


def load_dataset(dataset_dir: Path) -> tuple[list[Question], list[Document], dict[str, Any]]:
    questions = read_jsonl(dataset_dir / "questions.jsonl", Question.from_dict)
    planted = read_jsonl(dataset_dir / "planted_docs.jsonl", Document.from_dict)
    return questions, planted, read_json(dataset_dir / "manifest.json")


def load_all_chunks(corpus_dir: Path, dataset_dir: Path, strategy: str) -> list[Chunk]:
    """Corpus chunks plus the planted near-miss chunks for one strategy."""
    planted = read_jsonl(dataset_dir / "planted_chunks" / f"{strategy}.jsonl", Chunk.from_dict)
    return load_chunks(corpus_dir, strategy) + planted

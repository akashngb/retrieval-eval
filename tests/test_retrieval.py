from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pytest

from retrieval_eval.retrieval import (
    BM25Retriever,
    DenseRetriever,
    HashingEmbedder,
    HybridRetriever,
    search_all,
)
from retrieval_eval.schema import Chunk


def _chunk(i: int, text: str, path: tuple[str, ...] = ()) -> Chunk:
    return Chunk(f"d#x-{i:04d}", "d", "x", i, 0, len(text), text, path)


CHUNKS = [
    _chunk(0, "name: Paris", ("France", "Government", "Capital")),
    _chunk(1, "name: Berlin", ("Germany", "Government", "Capital")),
    _chunk(2, "total: 68,512,806", ("France", "People and Society", "Population")),
    _chunk(3, "bananas are yellow and grow in bunches"),
    _chunk(4, "bananas are yellow and grow in bunches"),
]


def test_bm25_ranks_exact_match_first_and_breaks_ties_by_order() -> None:
    r = BM25Retriever()
    r.index(CHUNKS)
    hits = r.search("What is the capital of France?", 3)
    assert hits[0].chunk_id == "d#x-0000"
    tie = r.search("bananas", 2)
    assert [h.chunk_id for h in tie] == ["d#x-0003", "d#x-0004"]
    assert tie[0].score == pytest.approx(tie[1].score)


def test_bm25_unknown_terms_score_zero() -> None:
    r = BM25Retriever()
    r.index(CHUNKS)
    assert all(h.score == 0 for h in r.search("zzzz qqqq", 5))


def test_dense_with_hashing_embedder_and_cache(tmp_path: Path) -> None:
    r = DenseRetriever(HashingEmbedder(), cache_dir=tmp_path)
    r.index(CHUNKS)
    assert len(list(tmp_path.glob("*.npy"))) == 1
    top = r.search("France population total", 1)[0]
    assert top.chunk_id == "d#x-0002"
    r2 = DenseRetriever(HashingEmbedder(), cache_dir=tmp_path)
    r2.index(CHUNKS)  # loads from cache
    assert np.allclose(r.matrix, r2.matrix)


def test_hybrid_rrf_and_batch_search_agree() -> None:
    h = HybridRetriever([BM25Retriever(), DenseRetriever(HashingEmbedder())])
    h.index(CHUNKS)
    single = [h.search(q, 3) for q in ("capital of Germany", "bananas")]
    batch = search_all(h, ["capital of Germany", "bananas"], 3)
    assert single == batch
    assert single[0][0].chunk_id == "d#x-0001"
    # RRF score of a chunk ranked first by both retrievers is 2 / 61.
    assert single[0][0].score == pytest.approx(2 / 61)


@pytest.mark.skipif(os.environ.get("REVAL_TEST_DENSE") != "1", reason="downloads a model")
def test_real_embedding_model_ranks_paraphrase() -> None:  # pragma: no cover - optional
    from retrieval_eval.retrieval import FastEmbedEmbedder

    r = DenseRetriever(FastEmbedEmbedder())
    r.index(CHUNKS)
    assert r.search("Which city is France's seat of government?", 1)[0].chunk_id == "d#x-0000"

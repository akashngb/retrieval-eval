"""Baseline retrievers: BM25, dense (local embedding model), and reciprocal rank fusion."""

from __future__ import annotations

import math
from abc import ABC, abstractmethod
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import Protocol

import numpy as np
import numpy.typing as npt

from retrieval_eval.jsonio import sha256_text
from retrieval_eval.schema import Chunk, Retrieved
from retrieval_eval.text import content_tokens, tokenize

FloatArray = npt.NDArray[np.float32]


def _top_k(scores: npt.NDArray[np.floating], k: int) -> list[int]:
    """Indices of the k best scores; ties keep corpus order (stable sort)."""
    order = np.argsort(-scores, kind="stable")
    return [int(i) for i in order[:k]]


class Retriever(ABC):
    name: str

    @abstractmethod
    def index(self, chunks: Sequence[Chunk]) -> None: ...

    @abstractmethod
    def search(self, query: str, k: int) -> list[Retrieved]: ...


class BM25Retriever(Retriever):
    """Okapi BM25 over ``Chunk.context_text`` with a fixed tokenizer."""

    name = "bm25"

    def __init__(self, k1: float = 1.5, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self.chunk_ids: list[str] = []
        self.postings: dict[str, tuple[npt.NDArray[np.int64], npt.NDArray[np.float64]]] = {}
        self.idf: dict[str, float] = {}

    def index(self, chunks: Sequence[Chunk]) -> None:
        self.chunk_ids = [c.chunk_id for c in chunks]
        docs = [tokenize(c.context_text) for c in chunks]
        lengths = np.array([len(d) for d in docs], dtype=np.float64)
        avg = float(lengths.mean()) if len(docs) else 0.0
        norm = self.k1 * (1 - self.b + self.b * lengths / max(avg, 1e-9))
        raw: dict[str, tuple[list[int], list[float]]] = {}
        for i, toks in enumerate(docs):
            for term, tf in Counter(toks).items():
                ids, tfs = raw.setdefault(term, ([], []))
                ids.append(i)
                tfs.append(tf)
        n = len(docs)
        self.postings = {}
        self.idf = {}
        for term, (ids, tfs) in raw.items():
            idx = np.array(ids, dtype=np.int64)
            tf_arr = np.array(tfs, dtype=np.float64)
            self.postings[term] = (idx, tf_arr * (self.k1 + 1) / (tf_arr + norm[idx]))
            df = len(ids)
            self.idf[term] = math.log(1 + (n - df + 0.5) / (df + 0.5))

    def scores(self, query: str) -> npt.NDArray[np.float64]:
        scores = np.zeros(len(self.chunk_ids), dtype=np.float64)
        for term in content_tokens(query):
            if term in self.postings:
                idx, weight = self.postings[term]
                scores[idx] += self.idf[term] * weight
        return scores

    def search(self, query: str, k: int) -> list[Retrieved]:
        scores = self.scores(query)
        return [Retrieved(self.chunk_ids[i], float(scores[i])) for i in _top_k(scores, k)]


class Embedder(Protocol):
    name: str

    def embed_documents(self, texts: Sequence[str]) -> FloatArray: ...

    def embed_queries(self, texts: Sequence[str]) -> FloatArray: ...


class FastEmbedEmbedder:
    """Local ONNX embedding model through ``fastembed`` (CPU, no API calls)."""

    QUERY_PREFIX = "Represent this sentence for searching relevant passages: "

    def __init__(
        self,
        model_name: str = "BAAI/bge-small-en-v1.5",
        cache_dir: Path | None = None,
        batch_size: int = 64,
    ) -> None:
        from fastembed import TextEmbedding

        self.name = model_name
        self.batch_size = batch_size
        self.model = TextEmbedding(model_name, cache_dir=str(cache_dir) if cache_dir else None)

    def _embed(self, texts: Sequence[str]) -> FloatArray:
        vecs = list(self.model.embed(list(texts), batch_size=self.batch_size))
        return _l2(np.asarray(vecs, dtype=np.float32))

    def embed_documents(self, texts: Sequence[str]) -> FloatArray:
        return self._embed(texts)

    def embed_queries(self, texts: Sequence[str]) -> FloatArray:
        prefix = self.QUERY_PREFIX if "bge" in self.name.lower() else ""
        return self._embed([prefix + t for t in texts])


class HashingEmbedder:
    """Deterministic bag-of-words feature hashing. A test double, not a real model."""

    name = "hashing"

    def __init__(self, dim: int = 256) -> None:
        self.dim = dim

    def _embed(self, texts: Sequence[str]) -> FloatArray:
        out = np.zeros((len(texts), self.dim), dtype=np.float32)
        for i, t in enumerate(texts):
            for tok in content_tokens(t):
                h = int(sha256_text(tok)[:8], 16)
                out[i, h % self.dim] += 1.0 if (h >> 31) & 1 else -1.0
        return _l2(out)

    def embed_documents(self, texts: Sequence[str]) -> FloatArray:
        return self._embed(texts)

    def embed_queries(self, texts: Sequence[str]) -> FloatArray:
        return self._embed(texts)


def _l2(x: FloatArray) -> FloatArray:
    norms = np.linalg.norm(x, axis=1, keepdims=True)
    out: FloatArray = np.asarray(x / np.maximum(norms, 1e-12), dtype=np.float32)
    return out


class DenseRetriever(Retriever):
    """Cosine similarity over normalised embeddings, cached on disk by content hash."""

    name = "dense"

    def __init__(self, embedder: Embedder, cache_dir: Path | None = None) -> None:
        self.embedder = embedder
        self.cache_dir = cache_dir
        self.chunk_ids: list[str] = []
        self.matrix: FloatArray = np.zeros((0, 0), dtype=np.float32)

    def index(self, chunks: Sequence[Chunk]) -> None:
        self.chunk_ids = [c.chunk_id for c in chunks]
        texts = [c.context_text for c in chunks]
        cache: Path | None = None
        if self.cache_dir is not None:
            key = sha256_text(self.embedder.name + "\x00" + "\x00".join(texts))[:16]
            slug = self.embedder.name.replace("/", "_")
            cache = self.cache_dir / f"{slug}-{key}.npy"
            if cache.exists():
                self.matrix = np.load(cache)
                return
        self.matrix = self.embedder.embed_documents(texts)
        if cache is not None:
            cache.parent.mkdir(parents=True, exist_ok=True)
            np.save(cache, self.matrix)

    def scores_many(self, queries: Sequence[str]) -> npt.NDArray[np.float32]:
        q = self.embedder.embed_queries(queries)
        result: npt.NDArray[np.float32] = q @ self.matrix.T
        return result

    def search(self, query: str, k: int) -> list[Retrieved]:
        return self.search_many([query], k)[0]

    def search_many(self, queries: Sequence[str], k: int) -> list[list[Retrieved]]:
        all_scores = self.scores_many(queries)
        return [
            [Retrieved(self.chunk_ids[i], float(row[i])) for i in _top_k(row, k)]
            for row in all_scores
        ]


class HybridRetriever(Retriever):
    """Reciprocal rank fusion: score = sum over retrievers of 1 / (rrf_k + rank)."""

    name = "hybrid"

    def __init__(self, retrievers: Sequence[Retriever], rrf_k: int = 60, depth: int = 100) -> None:
        self.retrievers = list(retrievers)
        self.rrf_k = rrf_k
        self.depth = depth
        self.order: dict[str, int] = {}

    def index(self, chunks: Sequence[Chunk]) -> None:
        self.order = {c.chunk_id: i for i, c in enumerate(chunks)}
        for r in self.retrievers:
            r.index(chunks)

    def fuse(self, rankings: Sequence[list[Retrieved]], k: int) -> list[Retrieved]:
        fused: dict[str, float] = {}
        for ranking in rankings:
            for rank, hit in enumerate(ranking, start=1):
                fused[hit.chunk_id] = fused.get(hit.chunk_id, 0.0) + 1.0 / (self.rrf_k + rank)
        best = sorted(fused.items(), key=lambda kv: (-kv[1], self.order[kv[0]]))
        return [Retrieved(cid, score) for cid, score in best[:k]]

    def search(self, query: str, k: int) -> list[Retrieved]:
        return self.fuse([r.search(query, self.depth) for r in self.retrievers], k)


def search_all(retriever: Retriever, queries: Sequence[str], k: int) -> list[list[Retrieved]]:
    """Batch search; dense models embed all queries in one pass."""
    if isinstance(retriever, DenseRetriever):
        return retriever.search_many(queries, k)
    if isinstance(retriever, HybridRetriever):
        per = [search_all(r, queries, retriever.depth) for r in retriever.retrievers]
        return [retriever.fuse([p[i] for p in per], k) for i in range(len(queries))]
    return [retriever.search(q, k) for q in queries]

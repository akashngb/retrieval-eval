from __future__ import annotations

from pathlib import Path

import pytest

from retrieval_eval.generate import GenerationConfig
from retrieval_eval.pipeline import generate_dataset, ingest

FIXTURES = Path(__file__).parent / "fixtures" / "factbook"
FIXTURE_CODES = ("fr", "gm", "ng", "ni", "pe", "ci", "ja", "ke", "au", "as", "uv", "sp")
SMALL = GenerationConfig(
    seed=3,
    n_single_hop=12,
    n_multi_hop=12,
    n_unanswerable=6,
    n_adversarial=12,
    adversarial_pool_fraction=0.3,
)


@pytest.fixture(scope="session")
def workspace(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """An offline corpus + dataset built from the trimmed Factbook fixtures."""
    ws = tmp_path_factory.mktemp("ws")
    ingest(
        ws / "corpus",
        raw_dir=FIXTURES,
        n_corpus=10,
        n_holdout=2,
        seed=1,
        codes=FIXTURE_CODES,
        max_words=40,
        overlap=10,
    )
    generate_dataset(ws / "corpus", ws / "dataset", SMALL)
    return ws

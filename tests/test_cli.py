"""End-to-end CLI test on the offline fixture corpus (BM25 + hashing dense, no downloads)."""

from __future__ import annotations

import json
from pathlib import Path

from conftest import FIXTURE_CODES, FIXTURES

from retrieval_eval.cli import main


def test_full_pipeline_from_cli(tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    corpus, dataset, runs = tmp_path / "corpus", tmp_path / "dataset", tmp_path / "runs"
    common = ["--corpus", str(corpus), "--dataset", str(dataset)]
    assert (
        main(
            [
                "ingest",
                "--out",
                str(corpus),
                "--raw-dir",
                str(FIXTURES),
                "--n-corpus",
                "10",
                "--n-holdout",
                "2",
                "--seed",
                "1",
                "--codes",
                ",".join(FIXTURE_CODES),
                "--max-words",
                "40",
                "--overlap",
                "10",
            ]
        )
        == 0
    )
    assert (
        main(
            [
                "generate",
                "--corpus",
                str(corpus),
                "--out",
                str(dataset),
                "--seed",
                "3",
                "--n-single-hop",
                "10",
                "--n-multi-hop",
                "10",
                "--n-unanswerable",
                "5",
                "--n-adversarial",
                "10",
            ]
        )
        == 0
    )
    assert main(["validate", *common]) == 0
    capsys.readouterr()

    for name, extra in (("bm25", []), ("hybrid", ["--embedder", "hashing"])):
        retriever = "bm25" if name == "bm25" else "hybrid"
        assert (
            main(
                [
                    "run",
                    *common,
                    "--out",
                    str(runs / name),
                    "--retriever",
                    retriever,
                    "--cache",
                    str(tmp_path / "cache"),
                    *extra,
                ]
            )
            == 0
        )
        summary = json.loads((runs / name / "summary.json").read_text())
        assert set(summary["metrics"]) >= {"single_hop", "multi_hop", "unanswerable", "adversarial"}

    assert main(["score", "--run", str(runs / "bm25"), "--dataset", str(dataset)]) == 0
    assert (
        main(
            [
                "compare",
                "--base",
                str(runs / "bm25"),
                "--candidate",
                str(runs / "hybrid"),
                "--out",
                str(tmp_path / "diff.md"),
            ]
        )
        == 0
    )
    diff = (tmp_path / "diff.md").read_text()
    assert "## Transitions" in diff and "| all |" in diff

    for suffix in (".md", ".html"):
        out = tmp_path / f"report{suffix}"
        assert (
            main(["report", "--runs", str(runs / "bm25"), str(runs / "hybrid"), "--out", str(out)])
            == 0
        )
        assert "single_hop" in out.read_text()

    sheet, labels = tmp_path / "sheet.md", tmp_path / "labels.jsonl"
    assert (
        main(["review-sample", *common, "--n", "2", "--out", str(sheet), "--labels", str(labels)])
        == 0
    )
    assert len(labels.read_text().splitlines()) == 8


def test_validate_flags_a_corrupted_dataset(workspace: Path, tmp_path: Path) -> None:
    import shutil

    from retrieval_eval.validate import validate_dataset

    ds = tmp_path / "dataset"
    shutil.copytree(workspace / "dataset", ds)
    lines = (ds / "questions.jsonl").read_text().splitlines()
    row = json.loads(lines[0])
    row["reference"]["text"] = "definitely wrong"
    lines[0] = json.dumps(row)
    (ds / "questions.jsonl").write_text("\n".join(lines) + "\n")
    problems = validate_dataset(workspace / "corpus", ds)
    assert problems and "reference does not match" in problems[0]

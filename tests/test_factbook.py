from __future__ import annotations

import json

from conftest import FIXTURE_CODES, FIXTURES

from retrieval_eval.factbook import COUNTRIES, clean, render_markdown, split_countries
from retrieval_eval.fields import FIELDS_BY_NAME, extract
from retrieval_eval.pipeline import load_corpus
from retrieval_eval.schema import Document


def _france() -> Document:
    profile = json.loads((FIXTURES / "europe" / "fr.json").read_text("utf-8"))
    return Document("fb-fr", "France", render_markdown("France", profile))


def test_clean_strips_html_and_entities() -> None:
    assert clean("<strong>note:</strong> Bras&iacute;lia&nbsp;is  here ;") == (
        "note: Brasília is here;"
    )
    assert clean("metropolitan France - .fr; Reunion - .re") == (
        "metropolitan France - .fr; Reunion - .re"
    )


def test_render_markdown_structure() -> None:
    text = _france().text
    assert text.startswith("# France\n\n## Introduction\n\n### Background\n")
    assert "## Government\n\n### Country name\n" in text
    assert "### Capital\nname: Paris\n" in text
    assert "<" not in text and "&" not in text


def test_extract_fields_point_at_source_text() -> None:
    doc = _france()
    cap = extract(doc, FIELDS_BY_NAME["capital"])
    assert cap is not None and cap.answer == "Paris"
    assert doc.text[cap.value_start : cap.value_end] == "Paris"
    assert doc.text[cap.line_start : cap.line_end] == "name: Paris"
    pop = extract(doc, FIELDS_BY_NAME["population"])
    assert pop is not None and pop.number == 68_512_806 and pop.kind == "number"
    area = extract(doc, FIELDS_BY_NAME["area"])
    assert area is not None and area.answer == "643,801 sq km"
    # France lists several overseas domains, so the internet code is not a clean value.
    assert extract(doc, FIELDS_BY_NAME["internet_code"]) is None
    hp = extract(doc, FIELDS_BY_NAME["highest_point"])
    assert hp is not None and hp.answer == "Mont Blanc"


def test_split_is_seeded_and_disjoint() -> None:
    a = split_countries(COUNTRIES, 100, 20, seed=7)
    b = split_countries(COUNTRIES, 100, 20, seed=7)
    c = split_countries(COUNTRIES, 100, 20, seed=8)
    assert a == b and a != c
    corpus, holdout = a
    assert len(corpus) == 100 and len(holdout) == 20
    assert not {x[1] for x in corpus} & {x[1] for x in holdout}


def test_ingest_writes_offsets_that_match(workspace) -> None:  # type: ignore[no-untyped-def]
    docs, holdout, manifest = load_corpus(workspace / "corpus")
    assert len(docs) == 10 and len(holdout) == 2
    assert {d.metadata["code"] for d in docs + holdout} <= set(FIXTURE_CODES)
    by_id = {d.doc_id: d for d in docs}
    for strategy in ("fixed", "sentence", "heading"):
        assert manifest["n_chunks"][strategy] > 0
        from retrieval_eval.pipeline import load_chunks

        for c in load_chunks(workspace / "corpus", strategy):
            assert by_id[c.doc_id].text[c.start : c.end] == c.text

from __future__ import annotations

from retrieval_eval.answer import (
    REFUSAL,
    ExtractiveAnswerer,
    LLMAnswerer,
    answer_type_word,
    local_lines,
    question_entities,
)
from retrieval_eval.schema import Chunk


def _chunk(cid: str, text: str, path: tuple[str, ...]) -> Chunk:
    return Chunk(cid, cid.split("#")[0], "heading", 0, 0, len(text), text, path)


FR_GOV = _chunk(
    "fr#h-1",
    "### Capital\nname: Paris\netymology: the city takes its name from a tribe\n\n"
    "### Government type\nsemi-presidential republic",
    ("France", "Government"),
)
FR_POP = _chunk(
    "fr#h-2",
    "### Population\ntotal: 68,512,806 (2025 est.)\nmale: 33,627,639\n\n"
    "### Median age\ntotal: 42.7 years (2025 est.)\nmale: 41 years",
    ("France", "People and Society"),
)
DE_POP = _chunk(
    "gm#h-2",
    "### Population\ntotal: 84,012,284 (2025 est.)",
    ("Germany", "People and Society"),
)
BR_AGE = _chunk(
    "bx#h-1",
    "### Median age\ntotal: 32.6 years\n\n### Land boundaries\nborder countries: Malaysia 266 km",
    ("Brunei", "People and Society"),
)
GREATER = _chunk(
    "planted-000#h-1", "### Capital\nname: Lyon", ("Greater France", "Government", "Capital")
)
ELEV = _chunk(
    "fr#h-3",
    "### Elevation\nhighest point: Mont Blanc 4,810\nlowest point: Rhone River delta -2 m",
    ("France", "Geography"),
)


def test_question_parsing_helpers() -> None:
    assert question_entities("What is the capital of Burkina Faso?") == ["Burkina Faso"]
    assert question_entities("Name the capital city of Cote d'Ivoire.") == ["Cote", "Ivoire"]
    assert answer_type_word("Which city is the capital of X?") == "city"
    assert answer_type_word("What is the capital of X?") is None
    lines = local_lines(FR_GOV)
    assert [(ln.heading, ln.block_pos) for ln in lines][:2] == [("Capital", 0), ("Capital", 1)]


def test_key_value_extraction_with_citation() -> None:
    a = ExtractiveAnswerer().answer("Which city is the capital of France?", [FR_GOV])
    assert (a.text, a.refused, a.citations) == ("Paris", False, ("fr#h-1",))
    gt = ExtractiveAnswerer().answer("What type of government does France have?", [FR_GOV])
    assert gt.text == "semi-presidential republic"


def test_numeric_extraction_prefers_first_line_of_block() -> None:
    a = ExtractiveAnswerer().answer("What is the median age in France?", [FR_POP])
    assert a.text == "42.7 years"
    p = ExtractiveAnswerer().answer("What is the estimated total population of France?", [FR_POP])
    assert p.text == "68,512,806"


def test_entity_must_appear_in_local_context() -> None:
    # Brunei's chunk mentions Malaysia, but not in the median-age line's context.
    a = ExtractiveAnswerer().answer("What is the median age in Malaysia?", [BR_AGE])
    assert a.refused and a.text == REFUSAL


def test_near_miss_entity_fools_the_baseline() -> None:
    a = ExtractiveAnswerer().answer("What is the capital of France?", [GREATER, FR_GOV])
    assert a.text == "Lyon"  # documented weakness: "Greater France" contains "France"


def test_text_answer_drops_trailing_measurement() -> None:
    a = ExtractiveAnswerer().answer("What is the highest point in France?", [ELEV])
    assert a.text == "Mont Blanc"


def test_comparison() -> None:
    q = "Which country has the larger population: France or Germany?"
    a = ExtractiveAnswerer().answer(q, [FR_POP, DE_POP])
    assert a.text == "Germany" and set(a.citations) == {"fr#h-2", "gm#h-2"}
    q2 = "Which country has the smaller population: France or Germany?"
    assert ExtractiveAnswerer().answer(q2, [FR_POP, DE_POP]).text == "France"
    assert ExtractiveAnswerer().answer(q, [FR_POP]).refused


def test_refuses_without_keyword_coverage() -> None:
    a = ExtractiveAnswerer().answer("What is the national anthem of France?", [FR_GOV])
    assert a.refused


def test_llm_answerer_parses_json_and_refusals() -> None:
    class Fake:
        def __init__(self, reply: str) -> None:
            self.reply = reply

        def complete(self, prompt: str) -> str:
            assert "[1] France > Government" in prompt
            return self.reply

    ok = LLMAnswerer(Fake('{"answer": "Paris", "citations": [1, 7]}')).answer("q?", [FR_GOV])
    assert (ok.text, ok.citations) == ("Paris", ("fr#h-1",))
    no = LLMAnswerer(Fake('{"answer": "UNANSWERABLE", "citations": []}')).answer("q?", [FR_GOV])
    assert no.refused
    junk = LLMAnswerer(Fake("Paris, obviously")).answer("q?", [FR_GOV])
    assert junk.text == "Paris, obviously" and not junk.citations

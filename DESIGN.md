# retrieval-eval: design

Status: phase 0 design, written before implementation. Sections marked
"decision" record choices made up front so results cannot be tuned after the
fact.

## 1. Scope

A Python toolkit that measures two things about a retrieval-augmented question
answering (RAG) system:

1. **Does retrieval find the right evidence?** Recall@k and MRR against gold
   supporting chunks.
2. **Does the answer stay faithful to that evidence?** Answer correctness
   against a graded reference, attribution precision of the cited chunks, and
   refusal behaviour when the corpus does not contain the answer.

In scope:

- corpus ingestion and three chunking strategies with exact character offsets
- generation of a graded question set in four categories
- baseline retrievers (BM25, dense, hybrid) and one simple answerer
- deterministic scorers, a per-category report, and a regression diff between
  two runs
- a CLI and a committed benchmark script that produces the README numbers

Out of scope: training retrievers, hosted LLM APIs (nothing leaves the machine),
a web UI, distributed execution.

## 2. Corpus

**Decision:** the CIA World Factbook country profiles, via the
`factbook/factbook.json` GitHub mirror pinned to commit
`144d6977b2b01ac1cbd220de754c0a005616760b`. The Factbook is a US government
work in the public domain.

Why this corpus:

- Real, public prose (country backgrounds, climate, economy overviews) gives a
  realistic retrieval problem with heavy lexical overlap between documents:
  every country has a "Population", "Area" and "Capital" section, so the
  retriever must match the entity, not just the field name.
- Semi-structured fields (for example `Capital > name: Paris`) let the template
  generator locate an exact answer span and its character offsets, so every
  gold label traces back to source text.
- It is reachable from the build environment (GitHub raw content) and small
  enough to embed on a laptop CPU.

Ingestion renders each country JSON into a Markdown document:

```
# France

## Government

### Capital
name: Paris
geographic coordinates: 48 52 N, 2 20 E
```

HTML tags are stripped and entities unescaped. Sections kept: Introduction,
Geography, People and Society, Government, Economy, Communications. A curated
list of sovereign states is split with a fixed seed into **corpus countries**
(ingested) and **holdout countries** (downloaded but never ingested, used only
to write unanswerable questions).

## 3. Data model

All artifacts are JSON Lines with one dataclass per line.

| Type | Key fields |
| --- | --- |
| `Document` | `doc_id`, `title`, `text`, `metadata` (source URL, commit, planted flag) |
| `Chunk` | `chunk_id = "{doc_id}#{strategy}-{index:04d}"`, `doc_id`, `strategy`, `start`, `end`, `text`, `heading_path` |
| `Evidence` | `doc_id`, `start`, `end` (the source line) and `value_start`, `value_end` (the answer inside it) |
| `ReferenceAnswer` | `text`, `aliases`, `kind` (`text`, `number`, `choice`, `refusal`), `tolerance` |
| `Question` | `qid`, `category`, `template`, `question`, `reference`, `evidence`, `supporting_chunk_ids` (per strategy, one group per evidence span), `distractor_doc_ids`, `meta` |
| `Prediction` | `qid`, `retrieved` (ranked chunk ids and scores), `answer`, `refused`, `citations` |

Invariant (property-tested): for every chunk, `doc.text[chunk.start:chunk.end] == chunk.text`.

Gold labels are stored as **evidence spans**, not chunk ids. A question's
supporting chunk ids for a strategy are, per evidence span, the chunks that
contain the whole answer value (falling back to chunks that overlap the line if
a boundary splits the value). Recall counts evidence spans, so a fact that sits
in two overlapping fixed windows is found when either window is retrieved. This keeps one question set valid across chunking strategies
and makes chunking strategies comparable on identical questions.

## 4. Chunking

"Token" means a whitespace-delimited word (`\S+`). This is documented rather
than hidden: it is tokenizer-independent and keeps offsets exact.

| Strategy | Rule |
| --- | --- |
| `fixed` | sliding windows of `size` words with `overlap` words of overlap (default 128 / 32) |
| `sentence` | split into sentences and lines, pack whole sentences up to `max_words` (default 128); an over-long sentence is split at word boundaries |
| `heading` | split at Markdown headings; pack whole `###` subsections within one `##` section up to `max_words`; oversized subsections fall back to sentence packing; never crosses a `##` boundary |

Every chunk records `heading_path` (for example `France > Government > Capital`),
the headings in force at the chunk start. Retrievers index
`heading_path + "\n" + text` for every strategy, so strategies differ only in
boundaries.

## 5. Question generation

Generation goes through a `QuestionGenerator` protocol. Two implementations:

- `TemplateGenerator` (default, free, deterministic given a seed)
- `LLMQuestionGenerator`, which calls a `TextModel` protocol. The shipped
  `OpenAICompatibleModel` talks to a local server such as llama.cpp or Ollama
  over HTTP. It is unit-tested against a fake model only, because no model
  server runs in the build environment.

### Fields used by templates

| Field | Example answer | Kind |
| --- | --- | --- |
| capital | Paris | text |
| population | 68,512,806 | number |
| area | 643,801 sq km | number |
| internet code | .fr | text |
| highest point | Mont Blanc | text |
| median age | 42.6 years | number |
| government type | semi-presidential republic | text |
| coastline | 4,853 km | number |

Each template has two or three paraphrases chosen with the seeded RNG so
questions are not lexically identical to the field heading.

### Categories

| Category | Construction | Gold evidence |
| --- | --- | --- |
| single-hop | one field of one corpus country | one span |
| multi-hop | **bridge**: "What is the population of the country whose capital is Ouagadougou?"; **comparison**: "Which country has the larger total area: A or B?" | two spans (bridge capital + target field, or both compared fields) |
| unanswerable | a single-hop template about a holdout country | none; reference kind `refusal` |
| adversarial distractor | a single-hop template, plus a planted near-miss document | one span; the planted document id is recorded |

Planted near-miss documents mimic the Factbook format exactly but are about a
fictional entity whose name contains the target name ("Greater France",
"New Austria") and carry a different value for the asked field, taken from
another corpus country. They are marked `planted: true` in metadata and live in
a separate file so they can be removed.

Country pools are disjoint: countries used for adversarial questions are not
used for single-hop or multi-hop questions, so planted documents cannot
contaminate the other categories. Single-hop and adversarial questions draw from
the same template distribution, so their accuracy gap isolates the effect of
the distractor.

### Automatic validation (every item)

- the answer string occurs inside the evidence span text
- answers are short and clean (no `;`, notes or parentheses in text answers)
- bridge capitals are unique in the corpus and do not contain the country name
- comparison values differ by at least 5 percent
- unanswerable: the answer value does not occur anywhere in the corpus,
  planted documents included, and the holdout country is not a document title
- planted documents do not contain the gold answer
- question text is unique

Items that fail are dropped and the drop counts are written to the manifest.

### Hand-checked sample

`reval review-sample` writes a Markdown sheet with the question, reference
and evidence text for a seeded sample. Labels are stored in
`benchmark/hand_labels/`. These are read and labelled by the agent that built
the project (Claude Code), not by a human annotator; the README says so.

## 6. Baselines

- **BM25** (Okapi, k1 = 1.5, b = 0.75), implemented in NumPy with a fixed
  tokenizer and deterministic tie-breaking by chunk order.
- **Dense**: `BAAI/bge-small-en-v1.5` (quantized ONNX through `fastembed`),
  cosine similarity, bge query instruction prefix, embeddings cached on disk by
  content hash.
- **Hybrid**: reciprocal rank fusion of BM25 and dense (k = 60).
- **Extractive answerer**: a heuristic reader. It splits the top-5 chunks into
  lines, scores lines by weighted question-term overlap, requires every named
  entity of the question to appear in the chunk context, and extracts a value
  (the right-hand side of a `key: value` line, a number for numeric questions,
  or one of the two options for comparisons). It refuses when no line passes
  the entity check or keyword coverage is below 0.5. Thresholds are fixed here,
  before any results are seen.
- **LLMAnswerer**: optional, uses `TextModel`; not benchmarked here.

## 7. Scorers

All scorers are deterministic. No model judge is used.

| Metric | Definition |
| --- | --- |
| recall@k | fraction of a question's supporting chunks found in the top k (k = 1, 5, 10) |
| all@k | 1 if every supporting chunk is in the top k (matters for multi-hop) |
| MRR@10 | 1 / rank of the first supporting chunk, 0 if outside the top 10 |
| correctness | graded score in {0, 0.5, 1}: text exact match on any alias = 1, token F1 ≥ 0.5 = 0.5; numbers within 0.5 % = 1, within 5 % = 0.5; choice must name the right option only; refusal questions score 1 only if the system refused |
| pass | correctness = 1 (used for regression transitions) |
| attribution precision | over answered questions with citations: cited chunks that are gold supporting chunks, counted only when the answer is graded correct (> 0), divided by all cited chunks |
| refusal rate | share of unanswerable questions refused; false refusal rate on answerable ones is reported alongside |
| distractor win rate | adversarial questions where a planted chunk ranks above every gold chunk |

The attribution scorer is a proxy (it trusts gold spans). Its agreement with
hand labels on a sample of citations is measured and reported (accuracy and
Cohen's kappa). Implementation note: the first draft said "contains the
predicted value"; that fails for bridge questions, where the capital chunk is
needed evidence but does not contain the answer, so the rule above replaced it.

Implementation note on the reader: during development the reader's line
selection was fixed (local heading per line, entity check on the line's own
context, answer-type word removed from keywords, tie-breaks by heading match
and position in block) on a separate dev dataset (split seed 202, generation
seed 101). The thresholds above were not changed.

## 8. Regression mode

`reval compare BASE CANDIDATE` joins per-question scores by `qid` and reports:

- counts of pass→fail, fail→pass, pass→pass, fail→fail, overall and per category
- metric deltas per category
- the list of regressed questions with both answers

Runs over different question sets are rejected (dataset hashes must match).

## 9. CLI

```
reval ingest    --out WS/corpus [--raw-dir DIR] [--n-holdout N] [--seed S]
reval generate  --corpus WS/corpus --out WS/dataset [--seed S] [--n-* N]
reval validate  --dataset WS/dataset
reval review-sample --dataset WS/dataset --n 40 --out sheet.md
reval run       --corpus WS/corpus --dataset WS/dataset --chunker heading --retriever bm25 --out WS/runs/NAME
reval score     --run WS/runs/NAME
reval compare   --base WS/runs/A --candidate WS/runs/B --out diff.md
reval report    --runs WS/runs/A WS/runs/B --out report.md|report.html
```

## 10. Test plan

- **Chunking invariants (hypothesis):** offsets reproduce text exactly; chunks
  are ordered and non-empty; every non-whitespace character is covered; word
  limits hold; fixed windows overlap by the configured amount; heading chunks
  never cross a `##` boundary; output is deterministic.
- **Ingestion:** rendering of fixture Factbook JSON (real files, trimmed),
  HTML stripping, holdout split determinism.
- **Generation:** every item's answer occurs in its evidence; unanswerable
  answers absent from the corpus; planted docs never contain the gold answer;
  same seed gives identical output; category counts.
- **Retrieval:** BM25 ranks an exact match first, ties broken by order; dense
  and hybrid with a fake hashing embedder; the real model runs only when
  `REVAL_TEST_DENSE=1`.
- **Answerer:** key-value extraction, numeric extraction, comparisons,
  refusals.
- **Scorers:** hand-computed recall/MRR cases, grading table, attribution,
  metric bounds as properties.
- **Regression:** transition counts on synthetic runs.
- **CLI end to end:** ingest → generate → run → score → compare → report on
  fixtures, offline, with BM25.

CI (GitHub Actions): ruff check, ruff format --check, mypy, pytest on Python
3.11, 3.12 and 3.13.

## 11. Measurement plan

`scripts/benchmark.py` runs the whole pipeline on the pinned corpus and writes
`benchmark/results.md` and `benchmark/results.json`, then rewrites the README
results block between markers. Nothing in the README results table is typed
by hand.

- Dataset: about 100 corpus countries and 20 holdout countries; target sizes
  150 single-hop, 150 multi-hop, 100 unanswerable, 150 adversarial (the
  actual counts after validation are reported).
- Seeds: split seed, generation seed and bootstrap seed are fixed and printed.
- Matrix: 3 chunkers × 3 retrievers with the extractive answerer.
- Headline, per retriever on the heading chunker: single-hop correctness
  minus adversarial correctness, with a 95 % bootstrap confidence interval,
  and the refusal rate on unanswerable questions.
- Regression demo: `compare` between BM25 and hybrid on the heading chunker.
- Scorer validity: hand-label agreement for items and attribution.

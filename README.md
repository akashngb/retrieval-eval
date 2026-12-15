# retrieval-eval

Evaluation toolkit for retrieval-augmented assistants: graded question sets, attribution scoring, regression mode.

`retrieval-eval` measures two things about a retrieval-augmented question answering (RAG)
system: **does it find the right evidence**, and **does its answer stay faithful to that
evidence**, including refusing when the corpus does not contain the answer. It builds a graded
question set from a real public corpus, runs baseline retrievers and a baseline reader, scores
them per question category, and diffs two runs question by question so a change that helps one
category and breaks another is visible.

Everything runs locally on a CPU. Nothing is sent to an external API.

## Why this is hard

- **Gold labels must be traceable.** A score is only as good as its reference. Every answer
  here points to a character span in a source document, and every chunk records its offsets,
  so any result can be traced back to the exact source text.
- **Chunking changes what "the right chunk" means.** The same fact lands in different chunks
  under different chunkers. Gold evidence is stored as spans, and supporting chunk ids are
  resolved per chunker, so chunkers are compared on identical questions.
- **Near misses fool retrievers and readers.** Adversarial questions plant a passage about a
  look-alike entity ("Greater France") that carries a different value for the same field.
  Lexical and embedding similarity both favour it.
- **Refusal is a capability.** Unanswerable questions ask about countries that were held out
  of the corpus. A system that always answers looks fine on accuracy and fails here.
- **Aggregate scores hide regressions.** Regression mode reports per-question pass→fail and
  fail→pass transitions, not just a delta in the mean.

## What is in the box

| Part | What it does |
| --- | --- |
| Ingestion | Downloads CIA World Factbook country profiles (public domain) pinned to one commit, renders them as Markdown, splits countries into corpus and holdout with a fixed seed |
| Chunking | `fixed` word windows with overlap, `sentence` packing, `heading`-aware packing; every chunk stores `doc_id`, `start`, `end`, heading path; invariants are property-tested with Hypothesis |
| Question generation | Four categories (single-hop, multi-hop, unanswerable, adversarial distractor), each with a graded reference answer and gold evidence spans; template generator by default, with a pluggable model interface (`TextModel`) for a local OpenAI-compatible server |
| Validation | Automatic checks on every item (`reval validate`) plus a hand-checked sample |
| Baselines | BM25, dense retrieval with `BAAI/bge-small-en-v1.5` (ONNX via fastembed), reciprocal-rank-fusion hybrid, and a heuristic extractive reader |
| Scorers | recall@k and MRR against gold evidence, graded answer correctness, attribution precision, refusal rate, distractor win rate; all deterministic |
| Regression mode | `reval compare` reports per-question transitions and per-category metric deltas |
| Reports | Markdown and HTML reports, plus a benchmark script that writes the results table below |

## Architecture

```mermaid
flowchart LR
    A[Factbook JSON<br/>pinned commit] -->|ingest| B[docs.jsonl<br/>holdout.jsonl]
    B -->|chunk x3| C[chunks/&lt;strategy&gt;.jsonl<br/>doc_id, start, end]
    B -->|generate| D[questions.jsonl<br/>reference + evidence spans]
    B -->|plant near misses| E[planted_docs.jsonl]
    E -->|chunk| C
    D -->|resolve spans to chunk ids| D
    C --> F{retriever<br/>bm25 / dense / hybrid}
    D --> F
    F -->|top-k chunks| G[answerer<br/>extractive / llm]
    G --> H[predictions.jsonl<br/>answer, refused, citations]
    H -->|score| I[scores.jsonl<br/>summary.json]
    I -->|compare A vs B| J[diff report<br/>pass to fail, fail to pass]
    I -->|report| K[report.md / report.html]
```

Source layout (`src/retrieval_eval/`):

| Module | Responsibility |
| --- | --- |
| `factbook.py` | download, HTML cleanup, Markdown rendering, seeded split |
| `chunking.py` | the three chunkers and heading-path tracking |
| `fields.py` | locate a field in rendered text and return exact value offsets |
| `generate.py` | `QuestionGenerator` protocol, `TemplateGenerator`, `ParaphrasingGenerator`, near-miss planting |
| `retrieval.py` | `BM25Retriever`, `DenseRetriever` (+ embedding cache), `HybridRetriever` |
| `answer.py` | `ExtractiveAnswerer`, `LLMAnswerer` |
| `scoring.py` | grading rules, per-question scores, aggregation, bootstrap intervals |
| `compare.py` | regression diff |
| `review.py`, `validate.py` | hand-review sheets, agreement, automatic checks |
| `pipeline.py`, `run.py`, `cli.py` | workspace layout, run execution, CLI |

## Question categories

| Category | Example | Gold |
| --- | --- | --- |
| single-hop | *What is the total area of Croatia in square kilometres?* | `total: 56,594 sq km` |
| multi-hop (bridge) | *What is the median age of the country whose capital is Brussels?* | Belgium's capital line and median-age line |
| multi-hop (comparison) | *Which country has the larger population: Namibia or Montenegro?* | both population lines |
| unanswerable | *What is the internet country code of Romania?* (Romania is held out) | the system should refuse |
| adversarial distractor | *What is the median age in Cambodia?* with a planted "Outer Cambodia" profile listing 40.9 years | Cambodia's own line |

Reference answers are graded: text answers get full credit for an exact normalised match with
the reference or an alias and half credit for token F1 ≥ 0.5; numbers get full credit within
0.5 % and half credit within 5 %; comparisons must name the right option only; unanswerable
questions get credit only for a refusal.

## Quick start

Python 3.11+.

```bash
pip install -e ".[dev,dense]"        # drop ",dense" to skip the embedding model

reval ingest   --out work/corpus                      # downloads ~120 profiles once into work/raw
reval generate --corpus work/corpus --out work/dataset --seed 13
reval validate --corpus work/corpus --dataset work/dataset
reval run      --corpus work/corpus --dataset work/dataset --retriever bm25   --out work/runs/bm25
reval run      --corpus work/corpus --dataset work/dataset --retriever hybrid --out work/runs/hybrid
reval score    --run work/runs/bm25 --dataset work/dataset   # run already scores; this re-scores
reval compare  --base work/runs/bm25 --candidate work/runs/hybrid --out work/diff.md
reval report   --runs work/runs/bm25 work/runs/hybrid --out work/report.html
```

`reval compare --fail-on-regression` exits with status 1 if any question went from pass to
fail, so it can gate CI. `reval review-sample` writes a review sheet and a JSONL label
template for hand checking items (or, with `--run`, citations).

To use a local open-weights model instead of templates or the extractive reader, start any
OpenAI-compatible server (llama.cpp `server`, Ollama, vLLM) and pass
`reval generate --paraphrase-model NAME --model-url http://localhost:8080/v1` or
`reval run --answerer llm --model NAME`. These paths are unit-tested against a fake model; no
benchmark numbers below use them.

## Results

All numbers below are written by `scripts/benchmark.py` (and copied into
`benchmark/results.md` and `benchmark/results.json`). Nothing in this block is typed by hand.
The full report is in `benchmark/report.md` (and `.html`), the regression diff between BM25
and hybrid is in `benchmark/compare_bm25-heading_vs_hybrid-heading.md`, and the generated
dataset is in `benchmark/dataset/`.

<!-- results:start -->
Reproduce with `python scripts/benchmark.py`. Corpus: 100 CIA World Factbook country
profiles (357,361 words) at commit `144d697`; 20 holdout countries for unanswerable questions.
Dataset: 550 questions (150 single-hop, 150 multi-hop, 100 unanswerable, 150 adversarial), 150 planted near-miss documents.
Seeds: split 7, generation 13, bootstrap 0. Answerer: extractive baseline, top 5 chunks.

**Headline (chunker = heading).** Gap = single-hop correctness minus adversarial-distractor correctness; 95 % percentile-bootstrap intervals.

| retriever | single-hop | adversarial | gap [95% CI] | distractor wins | unanswerable refusal [95% CI] | false refusal (answerable) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| bm25 | 0.560 | 0.097 | 0.463 [0.377, 0.550] | 0.893 | 0.890 [0.820, 0.950] | 0.440 |
| dense | 0.853 | 0.190 | 0.663 [0.583, 0.740] | 0.787 | 0.940 [0.890, 0.980] | 0.313 |
| hybrid | 0.747 | 0.163 | 0.583 [0.497, 0.667] | 0.847 | 0.900 [0.840, 0.950] | 0.331 |

**Retrieval and answers by category** (all runs):

| run | category | R@1 | R@5 | R@10 | all@10 | MRR@10 | correct | attrib. prec. |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| bm25-fixed | single_hop | 0.460 | 0.800 | 0.880 | 0.880 | 0.594 | 0.717 | 0.848 |
| bm25-fixed | multi_hop | 0.273 | 0.480 | 0.580 | 0.340 | 0.584 | 0.133 | 0.470 |
| bm25-fixed | adversarial | 0.040 | 0.640 | 0.767 | 0.767 | 0.315 | 0.063 | 0.036 |
| bm25-sentence | single_hop | 0.373 | 0.733 | 0.840 | 0.840 | 0.519 | 0.653 | 0.867 |
| bm25-sentence | multi_hop | 0.197 | 0.420 | 0.523 | 0.260 | 0.466 | 0.167 | 0.530 |
| bm25-sentence | adversarial | 0.047 | 0.580 | 0.747 | 0.747 | 0.294 | 0.077 | 0.051 |
| bm25-heading | single_hop | 0.367 | 0.600 | 0.720 | 0.720 | 0.464 | 0.560 | 0.832 |
| bm25-heading | multi_hop | 0.187 | 0.347 | 0.430 | 0.207 | 0.431 | 0.087 | 0.447 |
| bm25-heading | adversarial | 0.080 | 0.467 | 0.613 | 0.613 | 0.263 | 0.097 | 0.076 |
| dense-fixed | single_hop | 0.527 | 0.900 | 0.967 | 0.967 | 0.680 | 0.757 | 0.869 |
| dense-fixed | multi_hop | 0.303 | 0.753 | 0.837 | 0.700 | 0.737 | 0.307 | 0.810 |
| dense-fixed | adversarial | 0.073 | 0.827 | 0.947 | 0.947 | 0.387 | 0.137 | 0.118 |
| dense-sentence | single_hop | 0.433 | 0.827 | 0.887 | 0.887 | 0.600 | 0.713 | 0.877 |
| dense-sentence | multi_hop | 0.227 | 0.643 | 0.813 | 0.660 | 0.624 | 0.253 | 0.717 |
| dense-sentence | adversarial | 0.073 | 0.707 | 0.893 | 0.893 | 0.356 | 0.123 | 0.102 |
| dense-heading | single_hop | 0.620 | 0.993 | 1.000 | 1.000 | 0.767 | 0.853 | 0.962 |
| dense-heading | multi_hop | 0.357 | 0.717 | 0.827 | 0.693 | 0.788 | 0.267 | 0.907 |
| dense-heading | adversarial | 0.127 | 0.893 | 1.000 | 1.000 | 0.461 | 0.190 | 0.180 |
| hybrid-fixed | single_hop | 0.680 | 0.913 | 0.993 | 0.993 | 0.778 | 0.777 | 0.879 |
| hybrid-fixed | multi_hop | 0.297 | 0.633 | 0.747 | 0.540 | 0.685 | 0.293 | 0.682 |
| hybrid-fixed | adversarial | 0.080 | 0.907 | 0.940 | 0.940 | 0.428 | 0.117 | 0.094 |
| hybrid-sentence | single_hop | 0.507 | 0.900 | 0.967 | 0.967 | 0.671 | 0.780 | 0.921 |
| hybrid-sentence | multi_hop | 0.233 | 0.577 | 0.700 | 0.493 | 0.583 | 0.247 | 0.713 |
| hybrid-sentence | adversarial | 0.073 | 0.827 | 0.933 | 0.933 | 0.379 | 0.103 | 0.080 |
| hybrid-heading | single_hop | 0.513 | 0.853 | 0.960 | 0.960 | 0.660 | 0.747 | 0.889 |
| hybrid-heading | multi_hop | 0.243 | 0.543 | 0.700 | 0.467 | 0.604 | 0.207 | 0.750 |
| hybrid-heading | adversarial | 0.120 | 0.760 | 0.927 | 0.927 | 0.394 | 0.163 | 0.146 |

**Item validity (hand-checked sample):** 40 items, 100% judged valid.
**Attribution scorer vs hand labels** (60 citations from `bm25-heading`): accuracy 1.000, Cohen's κ 1.000. Correct answers citing a non-gold chunk (where the scorer may under-credit): bm25-heading 16, dense-heading 11, hybrid-heading 13.
<!-- results:end -->

How to read it: R@k is the share of gold evidence spans with a supporting chunk in the top k;
all@10 requires every span of a multi-hop question; "correct" is the mean graded correctness;
"distractor wins" is the share of adversarial questions where the planted chunk outranks every
gold chunk.

### Measurement notes

- **Hand-checked sample.** 40 generated items (10 per category) and 60 citations were labelled
  by reading the sheets in `benchmark/hand_labels/`. These labels were produced by the agent
  that built this project (Claude Code), not by an independent human annotator. A human pass
  is still to do.
- **No model judge.** All scorers are deterministic. Attribution uses gold evidence: a citation
  counts as supported when it is a gold chunk for the question and the answer is graded
  correct.
- **Dev/test separation.** The extractive reader's heuristics were debugged on a separate dev
  dataset (split seed 202, generation seed 101). One early smoke run on the benchmark seeds was
  inspected before that dev set existed; the reader's thresholds (top 5 chunks, coverage 0.5)
  were set in `DESIGN.md` before any run.

## Limitations

- **One corpus, semi-structured.** Templates rely on Factbook fields, so questions are
  factoid-style and fairly uniform. Results will not transfer directly to free-form documents.
- **Template questions.** Paraphrases are limited to two or three per field. The LLM
  paraphrasing path exists but was not run here (no local model server in the build
  environment).
- **Synthetic distractors.** Planted near misses use fictional entities ("Upper Poland") built
  from another country's real field block. They are deliberately adversarial and easier to
  spot for a human than real-world near misses.
- **Simple reader.** The extractive reader is a baseline: it has no paraphrase understanding
  and only does single-pass reading, so multi-hop bridge questions are mostly beyond it. Its
  scores measure the toolkit's ability to separate systems, not the ceiling.
- **Attribution scorer is gold-based.** It can under-credit a correct answer cited from a
  non-gold chunk that also states the fact. The benchmark reports how often that pattern
  occurs; the hand-label agreement covers only the extractive reader's citations.
- **Unanswerable = held-out entity.** Questions about missing fields of in-corpus entities are
  not generated.
- **CPU timing.** Embedding the 3,088–3,829 chunks per strategy takes several minutes on a 4-core
  CPU; vectors are cached on disk by content hash.

## Development

```bash
pip install -e ".[dev]"
ruff check . && ruff format --check . && mypy && pytest
REVAL_TEST_DENSE=1 pytest tests/test_retrieval.py   # also exercise the real embedding model
```

CI (GitHub Actions) runs lint, format, type checks and the test suite on Python 3.11, 3.12
and 3.13. Tests are offline: they use trimmed real Factbook profiles in `tests/fixtures/` and a
hashing embedder in place of the neural model.

Design decisions and the test and measurement plans are in [DESIGN.md](DESIGN.md).

## Data and licence

Corpus: [CIA World Factbook](https://github.com/factbook/factbook.json) country profiles, a
US government work in the public domain, pinned to commit `144d697`. Code: MIT.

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

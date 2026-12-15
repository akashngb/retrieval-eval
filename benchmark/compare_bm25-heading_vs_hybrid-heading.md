# Regression report: `bm25-heading` → `hybrid-heading`

A question passes when its graded correctness is 1.0.

## Transitions

| category | pass→fail | fail→pass | pass→pass | fail→fail |
| --- | ---: | ---: | ---: | ---: |
| single_hop | 1 | 29 | 83 | 37 |
| multi_hop | 2 | 20 | 11 | 117 |
| unanswerable | 1 | 2 | 88 | 9 |
| adversarial | 0 | 10 | 10 | 130 |
| all | 4 | 61 | 192 | 293 |

## Metric deltas (candidate − base)

| category | correctness | recall@5 | mrr@10 | attribution | refusal rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| single_hop | +0.187 | +0.253 | +0.196 | +0.057 | -0.167 |
| multi_hop | +0.120 | +0.197 | +0.173 | +0.303 | -0.127 |
| unanswerable | +0.010 | – | – | – | +0.010 |
| adversarial | +0.067 | +0.293 | +0.130 | +0.070 | -0.033 |
| all_answerable | +0.124 | +0.248 | +0.166 | +0.126 | -0.109 |

## Regressions (pass→fail): 4

| qid | category | base answer | candidate answer |
| --- | --- | --- | --- |
| `mh-compare-area-fb-gm-fb-to` | multi_hop | Germany | Togo |
| `mh-compare-population-fb-fr-fb-ws` | multi_hop | France | Samoa |
| `sh-government_type-fb-so` | single_hop | federal parliamentary republic | regional and local governing bodies continue to exist and c… |
| `un-population-fb-cf` | unanswerable | I cannot answer this from the provided documents. | 119,038,825 |

## Fixes (fail→pass): 61

| qid | category | base answer | candidate answer |
| --- | --- | --- | --- |
| `adv-area-fb-am` | adversarial | 43,094 sq km | 29,743 sq km |
| `adv-capital-fb-ac` | adversarial | I cannot answer this from the provided documents. | Saint John's |
| `adv-capital-fb-bo` | adversarial | by tradition, named after Romulus, one of the legendary fou… | Minsk |
| `adv-capital-fb-pe` | adversarial | Damascus | Lima |
| `adv-capital-fb-pp` | adversarial | I cannot answer this from the provided documents. | Port Moresby |
| `adv-capital-fb-tu` | adversarial | Islamabad | Ankara |
| `adv-highest_point-fb-am` | adversarial | Inyangani | Aragats Lerrnagagat' |
| `adv-highest_point-fb-cb` | adversarial | Pic la Selle | Phnum Aoral |
| `adv-median_age-fb-bx` | adversarial | 34.8 years | 32.6 years |
| `adv-median_age-fb-pp` | adversarial | 40.9 years | 21.9 years |
| `mh-compare-area-fb-ba-fb-ja` | multi_hop | I cannot answer this from the provided documents. | Japan |
| `mh-compare-area-fb-cu-fb-sg` | multi_hop | I cannot answer this from the provided documents. | Senegal |
| `mh-compare-area-fb-ei-fb-sp` | multi_hop | I cannot answer this from the provided documents. | Spain |
| `mh-compare-area-fb-ir-fb-uk` | multi_hop | I cannot answer this from the provided documents. | Iran |
| `mh-compare-area-fb-pk-fb-so` | multi_hop | I cannot answer this from the provided documents. | Pakistan |
| `mh-compare-area-fb-ve-fb-ha` | multi_hop | I cannot answer this from the provided documents. | Venezuela |
| `mh-compare-coastline-fb-be-fb-bt` | multi_hop | I cannot answer this from the provided documents. | Belgium |
| `mh-compare-coastline-fb-cm-fb-cd` | multi_hop | I cannot answer this from the provided documents. | Cameroon |
| `mh-compare-coastline-fb-da-fb-my` | multi_hop | I cannot answer this from the provided documents. | Denmark |
| `mh-compare-coastline-fb-ja-fb-sw` | multi_hop | I cannot answer this from the provided documents. | Japan |
| `mh-compare-median_age-fb-be-fb-bf` | multi_hop | I cannot answer this from the provided documents. | Belgium |
| `mh-compare-median_age-fb-bt-fb-td` | multi_hop | I cannot answer this from the provided documents. | Trinidad and Tobago |
| `mh-compare-median_age-fb-da-fb-gm` | multi_hop | I cannot answer this from the provided documents. | Germany |
| `mh-compare-median_age-fb-en-fb-bh` | multi_hop | Belize | Estonia |
| `mh-compare-median_age-fb-hr-fb-ku` | multi_hop | I cannot answer this from the provided documents. | Croatia |

… and 36 more.

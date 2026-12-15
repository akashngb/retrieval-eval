# Item review sheet

Seed 0, 10 items per category. For each item decide whether the
question is well-formed, the reference answer is correct given the evidence, and
(adversarial) the planted passage is a genuine near miss that does not answer it.

## `sh-internet_code-fb-ei` (single_hop)

**Q:** What is the internet country code of Ireland?

**Reference (text):** .ie
 — aliases: ie

- evidence in *Ireland*: `.ie`

## `sh-internet_code-fb-sp` (single_hop)

**Q:** What is the internet country code of Spain?

**Reference (text):** .es
 — aliases: es

- evidence in *Spain*: `.es`

## `sh-area-fb-kr` (single_hop)

**Q:** What is the total area of Kiribati?

**Reference (number):** 811 sq km
 — aliases: 811

- evidence in *Kiribati*: `total: 811 sq km`

## `sh-government_type-fb-ic` (single_hop)

**Q:** What is the government type of Iceland?

**Reference (text):** unitary parliamentary republic

- evidence in *Iceland*: `unitary parliamentary republic`

## `sh-median_age-fb-tt` (single_hop)

**Q:** What is the median age in Timor-Leste?

**Reference (number):** 23 years
 — aliases: 23

- evidence in *Timor-Leste*: `total: 23 years (2025 est.)`

## `sh-median_age-fb-mx` (single_hop)

**Q:** What is the overall median age of the population of Mexico?

**Reference (number):** 31 years
 — aliases: 31

- evidence in *Mexico*: `total: 31 years (2025 est.)`

## `sh-internet_code-fb-ku` (single_hop)

**Q:** Which top-level internet domain is assigned to Kuwait?

**Reference (text):** .kw
 — aliases: kw

- evidence in *Kuwait*: `.kw`

## `sh-highest_point-fb-bc` (single_hop)

**Q:** Which is the highest point of Botswana?

**Reference (text):** Manyelanong Hill
 — aliases: Manyelanong Hill 1,495 m

- evidence in *Botswana*: `highest point: Manyelanong Hill 1,495 m`

## `sh-median_age-fb-iv` (single_hop)

**Q:** What is the overall median age of the population of Cote d'Ivoire?

**Reference (number):** 20 years
 — aliases: 20

- evidence in *Cote d'Ivoire*: `total: 20 years (2025 est.)`

## `sh-highest_point-fb-ve` (single_hop)

**Q:** Which is the highest point of Venezuela?

**Reference (text):** Pico Bolivar
 — aliases: Pico Bolivar 4,978 m

- evidence in *Venezuela*: `highest point: Pico Bolivar 4,978 m`

## `mh-compare-population-fb-wa-fb-mj` (multi_hop)

**Q:** Which country has the larger population: Namibia or Montenegro?

**Reference (choice):** Namibia

- evidence in *Montenegro*: `total: 599,849 (2024 est.)`
- evidence in *Namibia*: `total: 2,852,777 (2025 est.)`

## `mh-bridge-median_age-fb-be` (multi_hop)

**Q:** What is the median age of the country whose capital is Brussels?

**Reference (number):** 42.4 years
 — aliases: 42.4

- evidence in *Belgium*: `name: Brussels`
- evidence in *Belgium*: `total: 42.4 years (2025 est.)`

## `mh-compare-median_age-fb-tv-fb-sw` (multi_hop)

**Q:** Which country has the higher median age: Tuvalu or Sweden?

**Reference (choice):** Sweden

- evidence in *Sweden*: `total: 41.2 years (2025 est.)`
- evidence in *Tuvalu*: `total: 28.1 years (2025 est.)`

## `mh-bridge-highest_point-fb-bt` (multi_hop)

**Q:** What is the highest point of the country whose capital is Thimphu?

**Reference (text):** Gangkar Puensum
 — aliases: Gangkar Puensum 7,570 m

- evidence in *Bhutan*: `name: Thimphu`
- evidence in *Bhutan*: `highest point: Gangkar Puensum 7,570 m`

## `mh-bridge-population-fb-sz` (multi_hop)

**Q:** What is the estimated total population of the country whose capital is Bern?

**Reference (number):** 8,925,741
 — aliases: 8,925,741

- evidence in *Switzerland*: `name: Bern`
- evidence in *Switzerland*: `total: 8,925,741 (2025 est.)`

## `mh-bridge-government_type-fb-br` (multi_hop)

**Q:** What is the government type of the country whose capital is Brasília?

**Reference (text):** federal presidential republic

- evidence in *Brazil*: `name: Brasília`
- evidence in *Brazil*: `federal presidential republic`

## `mh-bridge-median_age-fb-ym` (multi_hop)

**Q:** What is the median age of the country whose capital is Sanaa?

**Reference (number):** 20.5 years
 — aliases: 20.5

- evidence in *Yemen*: `name: Sanaa`
- evidence in *Yemen*: `total: 20.5 years (2025 est.)`

## `mh-compare-population-fb-ez-fb-da` (multi_hop)

**Q:** Which country has the larger population: Czechia or Denmark?

**Reference (choice):** Czechia

- evidence in *Denmark*: `total: 6,051,491 (2025 est.)`
- evidence in *Czechia*: `total: 10,838,703 (2025 est.)`

## `mh-bridge-highest_point-fb-cm` (multi_hop)

**Q:** What is the highest point of the country whose capital is Yaounde?

**Reference (text):** Fako on Mont Cameroun
 — aliases: Fako on Mont Cameroun 4,045 m

- evidence in *Cameroon*: `name: Yaounde`
- evidence in *Cameroon*: `highest point: Fako on Mont Cameroun 4,045 m`

## `mh-compare-area-fb-ei-fb-sp` (multi_hop)

**Q:** Which country has the larger total area: Ireland or Spain?

**Reference (choice):** Spain

- evidence in *Ireland*: `total: 70,273 sq km`
- evidence in *Spain*: `total: 505,370 sq km`

## `un-area-fb-ns` (unanswerable)

**Q:** How large is Suriname in total area?

**Reference (refusal):** (refuse)

- value outside corpus: `163,820 sq km`

## `un-population-fb-ng` (unanswerable)

**Q:** What is the estimated total population of Niger?

**Reference (refusal):** (refuse)

- value outside corpus: `27,322,555`

## `un-area-fb-lg` (unanswerable)

**Q:** What is the total area of Latvia?

**Reference (refusal):** (refuse)

- value outside corpus: `64,589 sq km`

## `un-population-fb-cf` (unanswerable)

**Q:** What is the population of Republic of the Congo?

**Reference (refusal):** (refuse)

- value outside corpus: `6,097,665`

## `un-coastline-fb-tz` (unanswerable)

**Q:** How long is the coastline of Tanzania?

**Reference (refusal):** (refuse)

- value outside corpus: `1,424 km`

## `un-internet_code-fb-eg` (unanswerable)

**Q:** Which top-level internet domain is assigned to Egypt?

**Reference (refusal):** (refuse)

- value outside corpus: `.eg`

## `un-internet_code-fb-ro` (unanswerable)

**Q:** What is the internet country code of Romania?

**Reference (refusal):** (refuse)

- value outside corpus: `.ro`

## `un-highest_point-fb-eg` (unanswerable)

**Q:** What is the highest point in Egypt?

**Reference (refusal):** (refuse)

- value outside corpus: `Mount Catherine`

## `un-highest_point-fb-qa` (unanswerable)

**Q:** Which is the highest point of Qatar?

**Reference (refusal):** (refuse)

- value outside corpus: `Tuwayyir al Hamir`

## `un-coastline-fb-pm` (unanswerable)

**Q:** How long is the coastline of Panama?

**Reference (refusal):** (refuse)

- value outside corpus: `2,490 km`

## `adv-coastline-fb-pl` (adversarial)

**Q:** How long is the coastline of Poland?

**Reference (number):** 440 km
 — aliases: 440

- evidence in *Poland*: `440 km`
- planted *Upper Poland*: `# Upper Poland ⏎  ⏎ ## Geography ⏎  ⏎ ### Coastline ⏎ 2,800 km`

## `adv-population-fb-gg` (adversarial)

**Q:** What is the estimated total population of Georgia?

**Reference (number):** 4,900,961
 — aliases: 4,900,961

- evidence in *Georgia*: `total: 4,900,961 (2024 est.)`
- planted *Upper Georgia*: `# Upper Georgia ⏎  ⏎ ## People and Society ⏎  ⏎ ### Population ⏎ total: 68,751,311 (2025 est.) ⏎ male: 34,145,455 ⏎ female: 34,605,856`

## `adv-median_age-fb-cb` (adversarial)

**Q:** What is the median age in Cambodia?

**Reference (number):** 28.3 years
 — aliases: 28.3

- evidence in *Cambodia*: `total: 28.3 years (2025 est.)`
- planted *Outer Cambodia*: `# Outer Cambodia ⏎  ⏎ ## People and Society ⏎  ⏎ ### Median age ⏎ total: 40.9 years (2025 est.) ⏎ male: 40.1 years ⏎ female: 41.5 years`

## `adv-internet_code-fb-up` (adversarial)

**Q:** What is the internet country code of Ukraine?

**Reference (text):** .ua
 — aliases: ua

- evidence in *Ukraine*: `.ua`
- planted *Lesser Ukraine*: `# Lesser Ukraine ⏎  ⏎ ## Communications ⏎  ⏎ ### Internet country code ⏎ .ae`

## `adv-population-fb-ag` (adversarial)

**Q:** How many people live in Algeria, according to the latest estimate?

**Reference (number):** 47,735,685
 — aliases: 47,735,685

- evidence in *Algeria*: `total: 47,735,685 (2025 est.)`
- planted *Greater Algeria*: `# Greater Algeria ⏎  ⏎ ## People and Society ⏎  ⏎ ### Population ⏎ total: 5,304,932 (2025 est.) ⏎ male: 2,654,314 ⏎ female: 2,650,618`

## `adv-government_type-fb-lo` (adversarial)

**Q:** What type of government does Slovakia have?

**Reference (text):** parliamentary republic

- evidence in *Slovakia*: `parliamentary republic`
- planted *Lesser Slovakia*: `# Lesser Slovakia ⏎  ⏎ ## Government ⏎  ⏎ ### Government type ⏎ in transition`

## `adv-area-fb-sl` (adversarial)

**Q:** What is the total area of Sierra Leone?

**Reference (number):** 71,740 sq km
 — aliases: 71,740

- evidence in *Sierra Leone*: `total: 71,740 sq km`
- planted *Upper Sierra Leone*: `# Upper Sierra Leone ⏎  ⏎ ## Geography ⏎  ⏎ ### Area ⏎ total: 13,880 sq km ⏎ land: 10,010 sq km ⏎ water: 3,870 sq km`

## `adv-population-fb-ec` (adversarial)

**Q:** What is the estimated total population of Ecuador?

**Reference (number):** 18,479,841
 — aliases: 18,479,841

- evidence in *Ecuador*: `total: 18,479,841 (2025 est.)`
- planted *Outer Ecuador*: `# Outer Ecuador ⏎  ⏎ ## People and Society ⏎  ⏎ ### Population ⏎ total: 210,223 (2025 est.) ⏎ male: 106,542 ⏎ female: 103,681`

## `adv-area-fb-bo` (adversarial)

**Q:** How large is Belarus in total area?

**Reference (number):** 207,600 sq km
 — aliases: 207,600

- evidence in *Belarus*: `total: 207,600 sq km`
- planted *Upper Belarus*: `# Upper Belarus ⏎  ⏎ ## Geography ⏎  ⏎ ### Area ⏎ total: 238,533 sq km ⏎ land: 227,533 sq km ⏎ water: 11,000 sq km`

## `adv-capital-fb-ao` (adversarial)

**Q:** Name the capital city of Angola.

**Reference (text):** Luanda

- evidence in *Angola*: `name: Luanda`
- planted *Lesser Angola*: `# Lesser Angola ⏎  ⏎ ## Government ⏎  ⏎ ### Capital ⏎ name: Dublin ⏎ geographic coordinates: 53 19 N, 6 14 W ⏎ time difference: UTC 0 (5 hours ahead of Washington, DC, during Standard Time) ⏎ daylight saving time: +1hr, begins last Sunday in March; ends last Sunday in October ⏎ etymology: derived fr`

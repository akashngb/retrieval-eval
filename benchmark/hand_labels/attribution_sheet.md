# Attribution review sheet

Run `bm25-heading`, seed 0. Label `supports: true` when the cited passage, read
on its own, states the claim "the answer to Q is A" for the entity the question asks
about. For comparison and bridge questions no single passage can state the whole claim:
label `true` when the passage correctly states one of the facts the (correct) answer
depends on, for the right entity. Do not use outside knowledge.

## `sh-coastline-fb-ir` / `fb-tu#heading-0007`

**Q:** What is the length of the coastline of Iran?  
**A:** 3,596 km

```
Turkey > Geography > Major rivers (by length in km)
### Major rivers (by length in km)
Euphrates river source (shared with Syria, Iran, and Iraq [m]) - 3,596 km; Tigris river source (shared with Syria, Iran, and Iraq [m]) - 1,950 km note: [s] after country name indicates river source; [m] after country name indicates river mouth

### Major watersheds (area sq km)
Indian Ocean drainage: (Persian Gulf) Tigris and Euphrates (918,044 sq km)
```

## `sh-government_type-fb-sg` / `fb-sg#heading-0014`

**Q:** What is the government type of Senegal?  
**A:** presidential republic

```
Senegal > Government
## Government

### Country name
conventional long form: Republic of Senegal
conventional short form: Senegal
local long form: République du Sénégal
local short form: Sénégal
former: Senegambia (along with The Gambia), Mali Federation
etymology: named for the Senegal River that forms the northern border of the country; the river's name may derive from "Azenegue," the Portuguese name for the Berber Zenaga people who lived north of the river, or it could come from a local word meaning "navigable"

### Government type
presidential republic

### Capital
name: Dakar
geographic coordinates: 14 44 N, 17 38 W
time difference: UTC 0 (5 hours ahead of Washington, D.C., during Standard Time)
etymology: the name comes from the Wolof word n'dakar, meaning "tamarind tree"
```

## `adv-capital-fb-am` / `fb-am#heading-0009`

**Q:** Which city is the capital of Armenia?  
**A:** most of the population is located in the northern half of the country

```
Armenia > Geography > Population distribution
### Population distribution
most of the population is located in the northern half of the country; the capital of Yerevan is home to more than five times as many people as Gyumri, the second-largest city in the country

### Natural hazards
occasionally severe earthquakes; droughts

### Geography - note
landlocked in the Lesser Caucasus Mountains; Sevana Lich (Lake Sevan) is the largest lake in this mountain range
```

## `mh-bridge-area-fb-cs` / `fb-cs#heading-0007`

**Q:** What is the total area of the country whose capital is San José?  
**A:** 1963

```
Costa Rica > Geography > Natural hazards
### Natural hazards
occasional earthquakes, hurricanes along Atlantic coast; frequent flooding of lowlands at onset of rainy season and landslides; active volcanoes volcanism: Arenal (1,670 m) is the most active volcano in Costa Rica; a 1968 eruption destroyed the town of Tabacon; Irazu (3,432 m), situated just east of San Jose, has the potential to spew ash over the capital city, as it did between 1963 and 1965; other historically active volcanoes include Miravalles, Poas, Rincon de la Vieja, and Turrialba

### Geography - note
four volcanoes, two of them active, rise near the capital of San Jose in the center of the country; one of the volcanoes, Irazu, erupted destructively in 1963-65
```

## `sh-population-fb-mj` / `fb-mj#heading-0010`

**Q:** What is the estimated total population of Montenegro?  
**A:** 98.9

```
Montenegro > People and Society > Gross reproduction rate
### Gross reproduction rate
0.88 (2025 est.)

### Drinking water source
improved: urban: urban: 99.2% of population (2022 est.)
improved: rural: rural: 98.2% of population (2022 est.)
improved: total: total: 98.9% of population (2022 est.)
unimproved: urban: urban: 0.8% of population (2022 est.)
unimproved: rural: rural: 1.8% of population (2022 est.)
unimproved: total: total: 1.1% of population (2022 est.)

### Health expenditure
Health expenditure (as % of GDP): 10.6% of GDP (2021)
Health expenditure (as % of national budget): 16.3% of national budget (2022 est.)

### Physician density
2.78 physicians/1,000 population (2023)

### Hospital bed density
3.8 beds/1,000 population (2020 est.)
```

## `sh-median_age-fb-jm` / `fb-jm#heading-0008`

**Q:** What is the overall median age of the population of Jamaica?  
**A:** 28.8 years

```
Jamaica > People and Society > Age structure
### Age structure
0-14 years: 23.8% (male 342,691/female 329,773)
15-64 years: 65.7% (male 914,364/female 941,816)
65 years and over: 10.4% (2024 est.) (male 140,440/female 154,629)

### Dependency ratios
total dependency ratio: 50.6 (2025 est.)
youth dependency ratio: 36 (2025 est.)
elderly dependency ratio: 14.6 (2025 est.)
potential support ratio: 6.9 (2025 est.)

### Median age
total: 28.8 years (2025 est.)
male: 30.1 years
female: 31.7 years

### Population growth rate
0.25% (2025 est.)

### Birth rate
16.08 births/1,000 population (2025 est.)

### Death rate
7.37 deaths/1,000 population (2025 est.)

### Net migration rate
-6.2 migrant(s)/1,000 population (2025 est.)

### Population distribution
population density is high throughout, but increases in and around Kingston, Montego Bay, and Port Esquivel
```

## `sh-government_type-fb-gm` / `fb-gm#heading-0014`

**Q:** What type of government does Germany have?  
**A:** federal parliamentary republic

```
Germany > Government
## Government

### Country name
conventional long form: Federal Republic of Germany
conventional short form: Germany
local long form: Bundesrepublik Deutschland
local short form: Deutschland
former: German Reich
etymology: the origin of the name is unclear; it may come from Celtic words meaning "neighboring people," or it may derive from Germanic words meaning either "spear man" or "head man;" the native designation "Deutsch" comes from the Old High German "diutisc" meaning "national"

### Government type
federal parliamentary republic
```

## `mh-compare-median_age-fb-so-fb-zi` / `fb-so#heading-0011`

**Q:** Which country has the higher median age: Somalia or Zimbabwe?  
**A:** Zimbabwe

```
Somalia > People and Society > Dependency ratios
### Dependency ratios
total dependency ratio: 100.5 (2025 est.)
youth dependency ratio: 97.1 (2025 est.)
elderly dependency ratio: 3.3 (2025 est.)
potential support ratio: 29.9 (2025 est.)

### Median age
total: 15.7 years (2025 est.)
male: 19.3 years
female: 18.9 years

### Population growth rate
3.32% (2025 est.)

### Birth rate
46.36 births/1,000 population (2025 est.)

### Death rate
11.22 deaths/1,000 population (2025 est.)

### Net migration rate
-1.91 migrant(s)/1,000 population (2025 est.)

### Population distribution
distribution varies greatly throughout the country; least densely populated areas are in the northeast and central regions, as well as areas along the Kenyan border; most populated areas are in and around the cities of Mogadishu, Marka, Boorama, Hargeysa, and Baidoa, as shown on this population distribution map
```

## `sh-median_age-fb-cg` / `fb-cg#heading-0026`

**Q:** What is the median age in Democratic Republic of the Congo?  
**A:** 18 years

```
Democratic Republic of the Congo > Government > Citizenship
### Citizenship
citizenship by birth: no
citizenship by descent only: at least one parent must be a citizen of the Democratic Republic of the Congo
dual citizenship recognized: no
residency requirement for naturalization: 5 years

### Suffrage
18 years of age; universal and compulsory
```

## `sh-capital-fb-cu` / `fb-cu#heading-0016`

**Q:** Which city is the capital of Cuba?  
**A:** Havana

```
Cuba > Government > Capital
### Capital
name: Havana
geographic coordinates: 23 07 N, 82 21 W
time difference: UTC-5 (same time as Washington, DC, during Standard Time)
daylight saving time: +1hr, begins second Sunday in March; ends first Sunday in November; note - Cuba has been known to alter the schedule of DST on short notice in an attempt to conserve electricity for lighting
etymology: Spanish soldier Diego VELAZQUEZ named the city San Cristobal de la Habana, or Saint Christopher of the Habana; "Habana" may have been the name of a local ethnic group, but the meaning of the word is unknown
```

## `adv-median_age-fb-bp` / `planted-120#heading-0001`

**Q:** What is the median age in Solomon Islands?  
**A:** 31.3 years

```
Greater Solomon Islands > People and Society
## People and Society

### Median age
total: 31.3 years (2025 est.)
male: 30.3 years
female: 31.7 years
```

## `sh-population-fb-bh` / `fb-bh#heading-0010`

**Q:** What is the population of Belize?  
**A:** 25

```
Belize > People and Society > Population distribution
### Population distribution
approximately 25% to 30% of the population lives in the former capital, Belize City; over half of the overall population is rural; population density is slightly higher in the north and east

### Urbanization
urban population: 46.6% of total population (2023)
rate of urbanization: 2.3% annual rate of change (2020-25 est.)

### Major urban areas - population
23,000 BELMOPAN (capital) (2018)

### Sex ratio
at birth: 1.05 male(s)/female
0-14 years: 1.03 male(s)/female
15-64 years: 0.96 male(s)/female
65 years and over: 0.99 male(s)/female
total population: 0.98 male(s)/female (2024 est.)

### Maternal mortality ratio
67 deaths/100,000 live births (2023 est.)

### Infant mortality rate
total: 11.3 deaths/1,000 live births (2025 est.)
male: 12.4 deaths/1,000 live births
female: 10.1 deaths/1,000 live births
```

## `adv-government_type-fb-sl` / `planted-074#heading-0001`

**Q:** What is the government type of Sierra Leone?  
**A:** parliamentary republic

```
Lesser Sierra Leone > Government
## Government

### Government type
parliamentary republic
```

## `mh-compare-area-fb-ym-fb-uz` / `fb-ym#heading-0008`

**Q:** Which country has the larger total area: Yemen or Uzbekistan?  
**A:** Yemen

```
Yemen > Geography
## Geography

### Location
Middle East, bordering the Arabian Sea, Gulf of Aden, and Red Sea, between Oman and Saudi Arabia

### Geographic coordinates
15 00 N, 48 00 E

### Map references
Middle East

### Area
total: 527,968 sq km
land: 527,968 sq km
water: 0 sq km
note: includes Perim, Socotra, the former Yemen Arab Republic (YAR or North Yemen), and the former People's Democratic Republic of Yemen (PDRY or South Yemen)

### Area - comparative
almost four times the size of Alabama; slightly larger than twice the size of Wyoming

### Land boundaries
total: 1,601 km
border countries: Oman 294 km; Saudi Arabia 1,307 km

### Coastline
1,906 km
```

## `sh-population-fb-us` / `fb-us#heading-0019`

**Q:** What is the population of United States?  
**A:** world's third-largest country by size (after Russia and Canada) and by population (after China and India); Mt.

```
United States > Geography > Geography - note
### Geography - note
note 1: world's third-largest country by size (after Russia and Canada) and by population (after China and India); Mt.
```

## `adv-coastline-fb-pe` / `planted-051#heading-0001`

**Q:** How long is the coastline of Peru?  
**A:** 12,429 km

```
Upper Peru > Geography
## Geography

### Coastline
12,429 km
```

## `adv-population-fb-gg` / `planted-141#heading-0001`

**Q:** What is the estimated total population of Georgia?  
**A:** 68,751,311

```
Upper Georgia > People and Society
## People and Society

### Population
total: 68,751,311 (2025 est.)
male: 34,145,455
female: 34,605,856
```

## `adv-highest_point-fb-am` / `planted-078#heading-0001`

**Q:** Name the highest elevation point in Armenia.  
**A:** Inyangani

```
Outer Armenia > Geography
## Geography

### Elevation
highest point: Inyangani 2,592 m
lowest point: junction of the Runde and Save Rivers 162 m
mean elevation: 961 m
```

## `mh-compare-median_age-fb-to-fb-sz` / `fb-to#heading-0016`

**Q:** Which country has the higher median age: Togo or Switzerland?  
**A:** Switzerland

```
Togo > Government > Suffrage
### Suffrage
18 years of age; universal
```

## `adv-coastline-fb-sl` / `planted-053#heading-0001`

**Q:** What is the length of the coastline of Sierra Leone?  
**A:** 37 km

```
Greater Sierra Leone > Geography
## Geography

### Coastline
37 km
```

## `adv-coastline-fb-ao` / `planted-040#heading-0001`

**Q:** What is the length of the coastline of Angola?  
**A:** 531 km

```
Greater Angola > Geography
## Geography

### Coastline
531 km
```

## `sh-area-fb-en` / `fb-en#heading-0002`

**Q:** How large is Estonia in total area?  
**A:** 45,228 sq km

```
Estonia > Geography
## Geography

### Location
Eastern Europe, bordering the Baltic Sea and Gulf of Finland, between Latvia and Russia

### Geographic coordinates
59 00 N, 26 00 E

### Map references
Europe

### Area
total: 45,228 sq km
land: 42,388 sq km
water: 2,840 sq km
note: includes 1,520 islands in the Baltic Sea

### Area - comparative
about twice the size of New Jersey

### Land boundaries
total: 657 km
border countries: Latvia 333 km; Russia 324 km

### Coastline
3,794 km

### Maritime claims
territorial sea: 12 nm
exclusive economic zone: limits as agreed to by Estonia, Finland, Latvia, Sweden, and Russia

### Climate
maritime; wet, moderate winters, cool summers

### Terrain
marshy, lowlands; flat in the north, hilly in the south
```

## `adv-median_age-fb-tp` / `planted-129#heading-0001`

**Q:** What is the median age in Sao Tome and Principe?  
**A:** 33.5 years

```
Greater Sao Tome and Principe > People and Society
## People and Society

### Median age
total: 33.5 years (2025 est.)
male: 34.6 years
female: 31.2 years
```

## `mh-compare-area-fb-ym-fb-uz` / `fb-uz#heading-0004`

**Q:** Which country has the larger total area: Yemen or Uzbekistan?  
**A:** Yemen

```
Uzbekistan > Geography
## Geography

### Location
Central Asia, north of Turkmenistan, south of Kazakhstan

### Geographic coordinates
41 00 N, 64 00 E

### Map references
Asia

### Area
total: 447,400 sq km
land: 425,400 sq km
water: 22,000 sq km

### Area - comparative
about four times the size of Virginia; slightly larger than California

### Land boundaries
total: 6,893 km
border countries: Afghanistan 144 km; Kazakhstan 2,330 km; Kyrgyzstan 1,314 km; Tajikistan 1,312 km; Turkmenistan 1,793 km

### Coastline
0 km (doubly landlocked)
note: Uzbekistan includes the southern portion of the Aral Sea with a 420 km shoreline

### Maritime claims
none (doubly landlocked)

### Climate
mostly mid-latitude desert, long, hot summers, mild winters; semiarid grassland in east
```

## `adv-capital-fb-bx` / `fb-bx#heading-0010`

**Q:** What is the capital of Brunei?  
**A:** Bandar Seri Begawan

```
Brunei > Government
## Government

### Country name
conventional long form: Brunei Darussalam
conventional short form: Brunei
local long form: Negara Brunei Darussalam
local short form: Brunei
etymology: derivation of the name is unclear; the name may come from the Sanskrit word bhumi, meaning "land" or "region"

### Government type
absolute monarchy or sultanate

### Capital
name: Bandar Seri Begawan
geographic coordinates: 4 53 N, 114 56 E
time difference: UTC+8 (13 hours ahead of Washington, DC, during Standard Time)
etymology: named in 1970 after Sultan Omar Ali SAIFUDDIEN III (1914-1986), who adopted the title of "Seri Begawan" (approximately meaning "honored lord") when he abdicated in 1967; "bandar" means "city" or "port" in Malay; the capital had previously been called Bandar Brunei (Brunei City)
```

## `adv-highest_point-fb-tu` / `planted-093#heading-0001`

**Q:** Name the highest elevation point in Turkey.  
**A:** Mount Fuji

```
Upper Turkey > Geography
## Geography

### Elevation
highest point: Mount Fuji 3,776 m
lowest point: Hachiro-gata -4 m
mean elevation: 438 m
```

## `un-area-fb-au` / `fb-gm#heading-0006`

**Q:** What is the total area of Austria?  
**A:** 540 sq km

```
Germany > Geography > Major lakes (area sq km)
### Major lakes (area sq km)
fresh water lake(s): Lake Constance (shared with Switzerland and Austria) - 540 sq km
salt water lake(s): Stettiner Haff/Zalew Szczecinski (shared with Poland) - 900 sq km

### Major rivers (by length in km)
Donau (Danube) river source (shared with Austria, Slovakia, Hungary, Croatia, Serbia, Bulgaria, Ukraine, Moldova, and Romania [m]) - 2,888 km; Elbe river mouth (shared with Czechia [s]) - 1,252 km; Rhein (Rhine) (shared with Switzerland [s], France, and Netherlands [m]) - 1,233 km note: [s] after country name indicates river source; [m] after country name indicates river mouth

### Major watersheds (area sq km)
Atlantic Ocean drainage: Rhine-Maas (198,735 sq km), (Black Sea) Danube (795,656 sq km)
```

## `adv-highest_point-fb-cb` / `planted-083#heading-0001`

**Q:** Which is the highest point of Cambodia?  
**A:** Pic la Selle

```
Lesser Cambodia > Geography
## Geography

### Elevation
highest point: Pic la Selle 2,674 m
lowest point: Caribbean Sea 0 m
mean elevation: 470 m
```

## `mh-compare-median_age-fb-so-fb-zi` / `fb-zi#heading-0011`

**Q:** Which country has the higher median age: Somalia or Zimbabwe?  
**A:** Zimbabwe

```
Zimbabwe > People and Society > Age structure
### Age structure
0-14 years: 38.3% (male 3,315,075/female 3,254,643)
15-64 years: 57.8% (male 4,758,120/female 5,152,773)
65 years and over: 3.9% (2024 est.) (male 270,595/female 399,146)

### Dependency ratios
total dependency ratio: 72.3 (2025 est.)
youth dependency ratio: 65.5 (2025 est.)
elderly dependency ratio: 6.8 (2025 est.)
potential support ratio: 14.7 (2025 est.)

### Median age
total: 21.3 years (2025 est.)
male: 20.3 years
female: 22 years

### Population growth rate
1.82% (2025 est.)

### Birth rate
28.18 births/1,000 population (2025 est.)

### Death rate
6.4 deaths/1,000 population (2025 est.)

### Net migration rate
-3.58 migrant(s)/1,000 population (2025 est.)
```

## `mh-compare-population-fb-sw-fb-it` / `fb-it#heading-0010`

**Q:** Which country has the larger population: Sweden or Italy?  
**A:** Sweden

```
Italy > People and Society > Population distribution
### Population distribution
a fairly even population distribution exists throughout most of the country, with coastal areas, the Po River Valley, and urban centers (particularly Milan, Rome, and Naples) attracting larger and denser populations

### Urbanization
urban population: 72% of total population (2023)
rate of urbanization: 0.27% annual rate of change (2020-25 est.)

### Major urban areas - population
4.316 million ROME (capital), 3.155 million Milan, 2.179 million Naples, 1.802 million Turin, 913,000 Bergamo, 850,000 Palermo (2023)

### Sex ratio
at birth: 1.06 male(s)/female
0-14 years: 1.05 male(s)/female
15-64 years: 0.97 male(s)/female
65 years and over: 0.79 male(s)/female
total population: 0.93 male(s)/female (2024 est.)

### Mother's mean age at first birth
31.4 years (2020 est.)

### Maternal mortality ratio
6 deaths/100,000 live births (2023 est.)
```

## `sh-highest_point-fb-ve` / `fb-ve#heading-0007`

**Q:** Which is the highest point of Venezuela?  
**A:** Pico Bolivar

```
Venezuela > Geography > Terrain
### Terrain
Andes Mountains and Maracaibo Lowlands in northwest; central plains (llanos); Guiana Highlands in southeast

### Elevation
highest point: Pico Bolivar 4,978 m
lowest point: Caribbean Sea 0 m
mean elevation: 450 m

### Natural resources
petroleum, natural gas, iron ore, gold, bauxite, other minerals, hydropower, diamonds

### Land use
agricultural land: 24.4% (2023 est.)
agricultural land: arable land: arable land: 2.9% (2023 est.)
agricultural land: permanent crops: permanent crops: 0.8% (2023 est.)
agricultural land: permanent pasture: permanent pasture: 20.6% (2023 est.)
forest: 53.5% (2023 est.)
other: 22.1% (2023 est.)

### Irrigated land
10,550 sq km (2012)

### Major lakes (area sq km)
salt water lake(s): Lago de Maracaibo - 13,010 sq km
```

## `adv-coastline-fb-tu` / `planted-055#heading-0001`

**Q:** How long is the coastline of Turkey?  
**A:** 515 km

```
Lesser Turkey > Geography
## Geography

### Coastline
515 km
```

## `mh-compare-area-fb-my-fb-cm` / `fb-cm#heading-0004`

**Q:** Which country has the larger total area: Malaysia or Cameroon?  
**A:** Cameroon

```
Cameroon > Geography
## Geography

### Location
Central Africa, bordering the Bight of Biafra, between Equatorial Guinea and Nigeria

### Geographic coordinates
6 00 N, 12 00 E

### Map references
Africa

### Area
total: 475,440 sq km
land: 472,710 sq km
water: 2,730 sq km

### Area - comparative
slightly larger than California; about four times the size of Pennsylvania

### Land boundaries
total: 5,018 km
border countries: Central African Republic 901 km; Chad 1,116 km; Republic of the Congo 494 km; Equatorial Guinea 183 km; Gabon 349 km; Nigeria 1975 km

### Coastline
402 km

### Maritime claims
territorial sea: 12 nm
contiguous zone: 24 nm

### Climate
varies with terrain, from tropical along coast to semiarid and hot in north
```

## `adv-median_age-fb-up` / `planted-131#heading-0001`

**Q:** What is the median age in Ukraine?  
**A:** 32.1 years

```
Greater Ukraine > People and Society
## People and Society

### Median age
total: 32.1 years (2025 est.)
male: 30 years
female: 33.8 years
```

## `adv-median_age-fb-cb` / `planted-122#heading-0001`

**Q:** What is the median age in Cambodia?  
**A:** 40.9 years

```
Outer Cambodia > People and Society
## People and Society

### Median age
total: 40.9 years (2025 est.)
male: 40.1 years
female: 41.5 years
```

## `sh-highest_point-fb-bc` / `fb-bc#heading-0005`

**Q:** Which is the highest point of Botswana?  
**A:** Manyelanong Hill

```
Botswana > Geography
## Geography

### Location
Southern Africa, north of South Africa

### Geographic coordinates
22 00 S, 24 00 E

### Map references
Africa

### Area
total: 581,730 sq km
land: 566,730 sq km
water: 15,000 sq km

### Area - comparative
slightly smaller than Texas; almost four times the size of Illinois

### Land boundaries
total: 4,347.15 km
border countries: Namibia 1,544 km; South Africa 1,969 km; Zambia 0.15 km; Zimbabwe 834 km

### Coastline
0 km (landlocked)

### Maritime claims
none (landlocked)

### Climate
semiarid; warm winters and hot summers

### Terrain
predominantly flat to gently rolling tableland; Kalahari Desert in southwest

### Elevation
highest point: Manyelanong Hill 1,495 m
lowest point: junction of the Limpopo and Shashe Rivers 513 m
mean elevation: 1,013 m
```

## `mh-bridge-coastline-fb-cs` / `fb-cs#heading-0007`

**Q:** What is the coastline length of the country whose capital is San José?  
**A:** 1963

```
Costa Rica > Geography > Natural hazards
### Natural hazards
occasional earthquakes, hurricanes along Atlantic coast; frequent flooding of lowlands at onset of rainy season and landslides; active volcanoes volcanism: Arenal (1,670 m) is the most active volcano in Costa Rica; a 1968 eruption destroyed the town of Tabacon; Irazu (3,432 m), situated just east of San Jose, has the potential to spew ash over the capital city, as it did between 1963 and 1965; other historically active volcanoes include Miravalles, Poas, Rincon de la Vieja, and Turrialba

### Geography - note
four volcanoes, two of them active, rise near the capital of San Jose in the center of the country; one of the volcanoes, Irazu, erupted destructively in 1963-65
```

## `adv-government_type-fb-ml` / `planted-069#heading-0001`

**Q:** What type of government does Mali have?  
**A:** in transition

```
Greater Mali > Government
## Government

### Government type
in transition
```

## `adv-area-fb-sl` / `planted-015#heading-0001`

**Q:** What is the total area of Sierra Leone?  
**A:** 13,880 sq km

```
Upper Sierra Leone > Geography
## Geography

### Area
total: 13,880 sq km
land: 10,010 sq km
water: 3,870 sq km
```

## `sh-government_type-fb-fr` / `fb-fr#heading-0020`

**Q:** What type of government does France have?  
**A:** semi-presidential republic

```
France > Government
## Government

### Country name
conventional long form: French Republic
conventional short form: France
local long form: République française
local short form: France
etymology: derives from the Latin name Francia, meaning "Land of the Franks"; the Franks were a group of Germanic tribes located along the middle and lower Rhine River in the 3rd century A.D.; the origin of the tribal name is unclear but may come from the Old German word franka, meaning "brave," or from a personal name such as Francio or Francus

### Government type
semi-presidential republic
```

## `sh-highest_point-fb-wz` / `fb-wz#heading-0004`

**Q:** Which is the highest point of Eswatini?  
**A:** Emlembe

```
Eswatini > Geography
## Geography

### Location
Southern Africa, between Mozambique and South Africa

### Geographic coordinates
26 30 S, 31 30 E

### Map references
Africa

### Area
total: 17,364 sq km
land: 17,204 sq km
water: 160 sq km

### Area - comparative
slightly smaller than New Jersey

### Land boundaries
total: 546 km
border countries: Mozambique 108 km; South Africa 438 km

### Coastline
0 km (landlocked)

### Maritime claims
none (landlocked)

### Climate
varies from tropical to near temperate

### Terrain
mostly mountains and hills; some moderately sloping plains

### Elevation
highest point: Emlembe 1,862 m
lowest point: Great Usutu River 21 m
mean elevation: 305 m

### Natural resources
asbestos, coal, clay, cassiterite, hydropower, forests, small gold and diamond deposits, quarry stone, and talc
```

## `mh-compare-area-fb-ic-fb-ly` / `fb-ly#heading-0007`

**Q:** Which country has the larger total area: Iceland or Libya?  
**A:** Libya

```
Libya > Geography
## Geography

### Location
Northern Africa, bordering the Mediterranean Sea, between Egypt, Tunisia, and Algeria

### Geographic coordinates
25 00 N, 17 00 E

### Map references
Africa

### Area
total: 1,759,540 sq km
land: 1,759,540 sq km
water: 0 sq km

### Area - comparative
about 2.5 times the size of Texas; slightly larger than Alaska

### Land boundaries
total: 4,339 km
border countries: Algeria 989 km; Chad 1,050 km; Egypt 1,115 km; Niger 342 km; Sudan 382 km; Tunisia 461 km

### Coastline
1,770 km

### Maritime claims
territorial sea: 12 nm
exclusive fishing zone: 62 nm
note: Gulf of Sidra closing line - 32 degrees, 30 minutes north

### Climate
Mediterranean along coast; dry, extreme desert interior
```

## `sh-highest_point-fb-wa` / `fb-wa#heading-0005`

**Q:** Name the highest elevation point in Namibia.  
**A:** Konigstein on Brandberg

```
Namibia > Geography > Elevation
### Elevation
highest point: Konigstein on Brandberg 2,573 m
lowest point: Atlantic Ocean 0 m
mean elevation: 1,141 m

### Natural resources
diamonds, copper, uranium, gold, silver, lead, tin, lithium, cadmium, tungsten, zinc, salt, hydropower, fish
note: suspected deposits of oil, coal, and iron ore

### Land use
agricultural land: 47.1% (2023 est.)
agricultural land: arable land: arable land: 1% (2023 est.)
agricultural land: permanent crops: permanent crops: 0% (2023 est.)
agricultural land: permanent pasture: permanent pasture: 46.2% (2023 est.)
forest: 9.8% (2023 est.)
other: 43.1% (2023 est.)

### Irrigated land
80 sq km (2012)
```

## `adv-area-fb-bo` / `planted-003#heading-0001`

**Q:** How large is Belarus in total area?  
**A:** 238,533 sq km

```
Upper Belarus > Geography
## Geography

### Area
total: 238,533 sq km
land: 227,533 sq km
water: 11,000 sq km
```

## `adv-capital-fb-bo` / `planted-024#heading-0001`

**Q:** Name the capital city of Belarus.  
**A:** by tradition, named after Romulus, one of the legendary founders of the city, but the name Romulus may instead derive from the city's name

```
Greater Belarus > Government
## Government

### Capital
name: Rome
geographic coordinates: 41 54 N, 12 29 E
time difference: UTC+1 (6 hours ahead of Washington, DC, during Standard Time)
daylight saving time: +1hr, begins last Sunday in March; ends last Sunday in October
etymology: by tradition, named after Romulus, one of the legendary founders of the city, but the name Romulus may instead derive from the city's name; the name Rome may come from an Etruscan name for the Tiber River, which was Roma or Ruma
```

## `sh-capital-fb-da` / `fb-da#heading-0011`

**Q:** What is the capital of Denmark?  
**A:** Copenhagen

```
Denmark > Government
## Government

### Country name
conventional long form: Kingdom of Denmark
conventional short form: Denmark
local long form: Kongeriget Danmark
local short form: Danmark
etymology: the name derives from the words Dane, a tribal name with unclear Germanic origins, and mark, a Danish word that refers to a march (borderland)

### Government type
parliamentary constitutional monarchy

### Capital
name: Copenhagen
geographic coordinates: 55 40 N, 12 35 E
time difference: UTC+1 (6 hours ahead of Washington, DC, during Standard Time)
daylight saving time: +1hr, begins last Sunday in March; ends last Sunday in October; note - applies to continental Denmark only, not to its North Atlantic components
etymology: name derives from the Danish words køber (merchant or buyer) and havn (harbor or port)
```

## `un-highest_point-fb-mz` / `fb-mi#heading-0006`

**Q:** Name the highest elevation point in Mozambique.  
**A:** junction of the Shire River and international boundary with Mozambique

```
Malawi > Geography
## Geography

### Location
Southern Africa, east of Zambia, west and north of Mozambique

### Geographic coordinates
13 30 S, 34 00 E

### Map references
Africa

### Area
total: 118,484 sq km
land: 94,080 sq km
water: 24,404 sq km

### Area - comparative
slightly smaller than Pennsylvania

### Land boundaries
total: 2,857 km
border countries: Mozambique 1,498 km; Tanzania 512 km; Zambia 847 km

### Coastline
0 km (landlocked)

### Maritime claims
none (landlocked)

### Climate
sub-tropical; rainy season (November to May); dry season (May to November)

### Terrain
narrow elongated plateau with rolling plains, rounded hills, some mountains

### Elevation
highest point: Sapitwa (Mount Mlanje) 3,002 m
lowest point: junction of the Shire River and international boundary with Mozambique 37 m
mean elevation: 779 m
```

## `adv-internet_code-fb-pp` / `planted-110#heading-0001`

**Q:** What is the internet country code of Papua New Guinea?  
**A:** .tv

```
Upper Papua New Guinea > Communications
## Communications

### Internet country code
.tv
```

## `sh-capital-fb-bu` / `fb-bu#heading-0014`

**Q:** Which city is the capital of Bulgaria?  
**A:** Sofia

```
Bulgaria > Government > Capital
### Capital
name: Sofia
geographic coordinates: 42 41 N, 23 19 E
time difference: UTC+2 (7 hours ahead of Washington, DC, during Standard Time)
daylight saving time: +1hr, begins last Sunday in March; ends last Sunday in October
etymology: named after the Church of Saint Sofia in the city, parts of which may date to the 4th century

### Administrative divisions
28 provinces ( oblasti, singular - oblast ); Blagoevgrad, Burgas, Dobrich, Gabrovo, Haskovo, Kardzhali, Kyustendil, Lovech, Montana, Pazardzhik, Pernik, Pleven, Plovdiv, Razgrad, Ruse, Shumen, Silistra, Sliven, Smolyan, Sofia, Sofia-Grad (Sofia City), Stara Zagora, Targovishte, Varna, Veliko Tarnovo, Vidin, Vratsa, Yambol

### Legal system
civil law
```

## `sh-government_type-fb-la` / `fb-la#heading-0014`

**Q:** What is the government type of Laos?  
**A:** communist party-led state

```
Laos > Government
## Government

### Country name
conventional long form: Lao People's Democratic Republic
conventional short form: Laos
local long form: Sathalanalat Paxathipatai Paxaxon Lao
local short form: Mueang Lao (unofficial)
abbreviation: Lao PDR
etymology: name means "Land of the Lao [people];" it derives from the name of the country's founder, Lao

### Government type
communist party-led state

### Capital
name: Vientiane (Viangchan)
geographic coordinates: 17 58 N, 102 36 E
time difference: UTC+7 (12 hours ahead of Washington, DC, during Standard Time)
etymology: the name Viangchan means "city of sandalwood" in Laotian; the standard spelling reflects French influence
```

## `sh-coastline-fb-ym` / `fb-ym#heading-0008`

**Q:** How long is the coastline of Yemen?  
**A:** 1,906 km

```
Yemen > Geography
## Geography

### Location
Middle East, bordering the Arabian Sea, Gulf of Aden, and Red Sea, between Oman and Saudi Arabia

### Geographic coordinates
15 00 N, 48 00 E

### Map references
Middle East

### Area
total: 527,968 sq km
land: 527,968 sq km
water: 0 sq km
note: includes Perim, Socotra, the former Yemen Arab Republic (YAR or North Yemen), and the former People's Democratic Republic of Yemen (PDRY or South Yemen)

### Area - comparative
almost four times the size of Alabama; slightly larger than twice the size of Wyoming

### Land boundaries
total: 1,601 km
border countries: Oman 294 km; Saudi Arabia 1,307 km

### Coastline
1,906 km
```

## `sh-area-fb-hr` / `fb-hr#heading-0004`

**Q:** What is the total area of Croatia in square kilometres?  
**A:** 56,594 sq km

```
Croatia > Geography
## Geography

### Location
Southeastern Europe, bordering the Adriatic Sea, between Bosnia and Herzegovina and Slovenia

### Geographic coordinates
45 10 N, 15 30 E

### Map references
Europe

### Area
total: 56,594 sq km
land: 55,974 sq km
water: 620 sq km

### Area - comparative
slightly smaller than West Virginia

### Land boundaries
total: 2,237 km
border countries: Bosnia and Herzegovina 956 km; Hungary 348 km; Montenegro 19 km; Serbia 314 km; Slovenia 600 km

### Coastline
5,835 km (mainland 1,777 km; islands 4,058 km)

### Maritime claims
territorial sea: 12 nm
continental shelf: 200-m depth or to the depth of exploitation

### Climate
Mediterranean and continental; continental climate predominant with hot summers and cold winters; mild winters, dry summers along coast
```

## `mh-compare-median_age-fb-uz-fb-cm` / `fb-uz#heading-0009`

**Q:** Which country has the higher median age: Uzbekistan or Cameroon?  
**A:** Uzbekistan

```
Uzbekistan > People and Society > Dependency ratios
### Dependency ratios
total dependency ratio: 57.3 (2025 est.)
youth dependency ratio: 46.3 (2025 est.)
elderly dependency ratio: 11.1 (2025 est.)
potential support ratio: 9 (2025 est.)

### Median age
total: 29.2 years (2025 est.)
male: 28.1 years
female: 29.8 years

### Population growth rate
1.26% (2025 est.)

### Birth rate
18.93 births/1,000 population (2025 est.)

### Death rate
5 deaths/1,000 population (2025 est.)

### Net migration rate
-1.31 migrant(s)/1,000 population (2025 est.)

### Population distribution
most of the population is concentrated in the fertile Fergana Valley in the easternmost arm of the country; the south has significant clusters of people, but the central and western deserts are sparsely populated
```

## `adv-area-fb-ac` / `planted-000#heading-0001`

**Q:** What is the total area of Antigua and Barbuda?  
**A:** 637,657 sq km

```
Outer Antigua and Barbuda > Geography
## Geography

### Area
total: 637,657 sq km
land: 627,337 sq km
water: 10,320 sq km
```

## `un-coastline-fb-eg` / `fb-rw#heading-0009`

**Q:** What is the length of the coastline of Egypt?  
**A:** 6,650 km

```
Rwanda > Geography > Major rivers (by length in km)
### Major rivers (by length in km)
Nile river source (shared with Tanzania, Uganda, South Sudan, Sudan, and Egypt [m]) - 6,650 km note: [s] after country name indicates river source; [m] after country name indicates river mouth

### Major watersheds (area sq km)
Atlantic Ocean drainage: Congo (3,730,881 sq km), (Mediterranean Sea) Nile (3,254,853 sq km)

### Population distribution
one of Africa's most densely populated countries; large concentrations tend to be in the central regions and along the shore of Lake Kivu in the west, as shown in this population distribution map
```

## `adv-population-fb-ch` / `fb-ch#heading-0025`

**Q:** How many people live in China, according to the latest estimate?  
**A:** 2015,

```
China > People and Society > People - note
### People - note
in October 2015, the Chinese Government announced that it would change its rules to allow all couples to have two children, loosening a 1979 mandate that restricted many couples to one child; the new policy was implemented on 1 January 2016 to address China’s rapidly aging population and future economic needs
```

## `sh-highest_point-fb-gh` / `fb-gh#heading-0007`

**Q:** Which is the highest point of Ghana?  
**A:** Mount Afadjato

```
Ghana > Geography > Elevation
### Elevation
highest point: Mount Afadjato 885 m
lowest point: Atlantic Ocean 0 m
mean elevation: 190 m

### Natural resources
gold, timber, industrial diamonds, bauxite, manganese, fish, rubber, hydropower, petroleum, silver, salt, limestone

### Land use
agricultural land: 55.4% (2023 est.)
agricultural land: arable land: arable land: 20.7% (2023 est.)
agricultural land: permanent crops: permanent crops: 11.9% (2023 est.)
agricultural land: permanent pasture: permanent pasture: 22.8% (2023 est.)
forest: 30.7% (2023 est.)
other: 13.9% (2023 est.)

### Irrigated land
360 sq km (2013)

### Major rivers (by length in km)
Volta river mouth (shared with Burkina Faso [s]) - 1,600 km note: [s] after country name indicates river source; [m] after country name indicates river mouth
```

## `adv-highest_point-fb-ml` / `planted-088#heading-0001`

**Q:** What is the highest point in Mali?  
**A:** Phu Bia

```
Lesser Mali > Geography
## Geography

### Elevation
highest point: Phu Bia 2,817 m
lowest point: Mekong River 70 m
mean elevation: 710 m
```

## `adv-government_type-fb-gg` / `planted-065#heading-0001`

**Q:** What is the government type of Georgia?  
**A:** parliamentary constitutional monarchy

```
Outer Georgia > Government
## Government

### Government type
parliamentary constitutional monarchy
```

## `sh-capital-fb-ja` / `fb-ja#heading-0016`

**Q:** Name the capital city of Japan.  
**A:** Tokyo

```
Japan > Government
## Government

### Country name
conventional long form: none
conventional short form: Japan
local long form: Nihon-koku/Nippon-koku
local short form: Nihon/Nippon
etymology: the English word for Japan comes from the Chinese name for the country, Cipangu; both Nihon and Nippon come from the Japanese words nichi, or "sun," and hon, or "origin," which is frequently translated as "Land of the Rising Sun"

### Government type
parliamentary constitutional monarchy

### Capital
name: Tokyo
geographic coordinates: 35 41 N, 139 45 E
time difference: UTC+9 (14 hours ahead of Washington, DC, during Standard Time)
etymology: originally known as Edo, meaning "estuary" because of its location on a bay; the name was changed to Tokyo, meaning "eastern capital," in 1868, as a contrast to Kyoto, the previous capital to the west
```

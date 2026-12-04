# Global Electricity and Economic Development

An annual country-level panel that joins Ember's electricity statistics to six World Bank development indicators. It is built for questions about how a country generates its power and how that relates to its income, growth and access to electricity, without first matching codes and reconciling two sources.

Everything needed to read, run and check the work is in this folder. The data file is included, and the notebook runs without a Kaggle account.

![Share of global electricity generation by source, 2000 to 2023](figures/generation_mix.png)

## Overview

Each row describes one country or economy in one calendar year. The electricity measures cover generation by fuel, demand, installed capacity, the generation mix, power-sector emissions and carbon intensity. The economic measures cover GDP, GDP per capita, GDP growth, population, electricity access and industry's share of GDP.

| | |
|---|---|
| Rows and columns | 5,287 rows, 27 columns |
| Coverage | 209 countries and economies, 2000 to 2025 (2024 and 2025 are partial) |
| Key | `iso3` and `year` (unique). Regional and income-group aggregates are excluded. |
| Joins | Left join from Ember, so 220 rows across nine entities have no World Bank match (`wb_match` is false) |
| Data file | [`global_electricity_economics.csv`](global_electricity_economics.csv) (about 1 MB) |

## Questions the starter notebook asks

1. What is in the data, and how complete is it?
2. How has the global electricity mix changed from 2000 to 2023?
3. Do richer countries have cleaner electricity?
4. Which economies have grown while their power-sector emissions fell?
5. What capacity factors do the capacity and generation columns imply, and how far can they be trusted?
6. How does electricity access relate to demand per person?

## Selected findings from the notebook

These are the notebook's own stated results. They are correlations and illustrations, not causal estimates.

- **Income and carbon intensity.** In 2023, across all countries the rank correlation between income and the carbon intensity of electricity is 0.06, because clean and carbon-intensive grids exist at every income level. Among large systems (at least 50 TWh) it is clearly negative at -0.40. Weighted by generation, the richest income quartile's electricity is about 40% less carbon-intensive than the poorest quartile's.

![Carbon intensity of electricity against income, 2023](figures/income_vs_carbon_intensity.png)

- **Decoupling.** The UK, Germany and the USA show absolute decoupling: their economies grew while power-sector emissions fell. By 2023 UK power emissions were about a third of their 2000 level while real GDP was up about 40%. In China and India emissions grew more slowly than GDP (China about 5.2 times against 6.2 times, India 3.3 against 4.0), which is relative decoupling. This compares two endpoint years for five chosen countries, so it is an illustration, not a test.

![Real GDP against power-sector emissions for five countries, 2000 = 100](figures/gdp_vs_power_emissions.png)

- **Summing countries works.** Country sums reproduce Ember's own world totals to at least 99.9% for 2000 to 2022 (99.99% for total generation).

## Method in brief

Ember's global yearly file and six World Bank WDI indicators are downloaded, reshaped and merged on ISO3 code and year, never on country names. Values are copied as published with no rounding, rescaling, imputation or unit conversion. `build_dataset.py` runs 58 automated structural and provenance checks, and the [Data Card](DATA_CARD.md) records them. The checks confirm schema, keys, aggregate exclusion, merge cardinality and cell-by-cell identity with the sources. They do not test whether values are physically plausible.

## Files

| File | Contents |
|---|---|
| [`global_electricity_economics.csv`](global_electricity_economics.csv) | The dataset |
| [`DATA_CARD.md`](DATA_CARD.md) | Column definitions, units, coverage, sources and limitations |
| [`starter_notebook.ipynb`](starter_notebook.ipynb) | Worked examples with saved outputs, readable directly on GitHub |
| [`build_dataset.py`](build_dataset.py) | Source download, reshape, merge and validation |
| [`figures/`](figures/) | Charts extracted unchanged from the notebook's saved outputs |
| [`requirements.txt`](requirements.txt) | Python packages needed to run the notebook |
| [`LICENSE`](LICENSE) | Data and code licences and their scope |

## Run it locally

No credentials are needed.

```sh
git clone https://github.com/cameaci/kaggle-published-works.git
cd kaggle-published-works/datasets/global-electricity-economic-development
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
jupyter lab starter_notebook.ipynb
```

Run the notebook from this folder. It looks for the CSV next to itself when it is not on Kaggle.

Checked on 4 December 2026: the notebook ran from a clean copy with no errors, and the printed output of all nine code cells matched the saved outputs. It produced the same seven figures.

To rebuild the dataset from the sources instead:

```sh
pip install pandas requests
python build_dataset.py --out-dir rebuild --cache-dir raw
```

Reproducing this exact release needs the original source snapshots. Both publishers can revise historical values, so a new download can differ.

## Important limitations

- **Uneven recent coverage.** Coverage falls from 208 entities in 2023 to 194 in 2024 and 95 in 2025. Europe and Asia account for 70 of the 95. Ukraine's series ends in 2022. Changes in unbalanced totals or averages can reflect which entities are present.
- **Estimated recent values.** Some recent Ember figures are estimated. Its demand projections use World Bank GDP projections, which can make demand and GDP comparisons circular. Check results without 2024 and 2025. The CSV does not flag projected values.
- **Capacity data.** In 92 rows, generation exceeds what the recorded positive total capacity could produce in 8,760 hours. A further 100 zero-capacity entries fail the rounding check described in the Data Card. Solar capacity mixes AC and DC conventions. Screen capacity-based ratios before use.
- **Emissions and prices.** Emissions are modelled lifecycle greenhouse gas estimates, and carbon intensity is per unit of electricity generated. GDP is in current US dollars while GDP per capita is in constant 2015 US dollars.
- **Territories.** Coverage can differ between sources. For France, check the treatment of overseas territories before combining electricity with population or GDP.
- **Sample sensitivity.** The income and intensity result depends on which countries are counted.

## Review status

The release received an independent audit with a pass verdict before publication.

## Licence and attribution

The CSV is distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit both sources, keep the licence link and say that the data were selected, reshaped and merged. Neither publisher endorses this compilation.

- **Ember** (2026), *Yearly Electricity Data*, global file, 1 December 2026 release. [ember-energy.org](https://ember-energy.org/data/yearly-electricity-data/)
- **The World Bank**, *World Development Indicators*, 11 November 2026 update (indicators NY.GDP.MKTP.CD, NY.GDP.PCAP.KD, NY.GDP.MKTP.KD.ZG, SP.POP.TOTL, EG.ELC.ACCS.ZS, NV.IND.TOTL.ZS). [World Development Indicators](https://databank.worldbank.org/source/world-development-indicators) · [data terms](https://data.worldbank.org/summary-terms-of-use)

The MIT licence covers the original Python in `build_dataset.py` and the original code in the notebook's code cells. The owner reserves rights in the original prose and figures. See [`LICENSE`](LICENSE) for the scope.

## Optional Kaggle publication

The same dataset and notebook are also published on Kaggle: [dataset](https://www.kaggle.com/datasets/zehrakamaci/global-electricity-economic-development) · [notebook](https://www.kaggle.com/code/zehrakamaci/electricity-and-economic-development-starter). The original standalone repository is [cameaci/global-electricity-economic-development](https://github.com/cameaci/global-electricity-economic-development).

The Kaggle page has an expected update frequency of Never and a description for every one of its 27 columns, and its usability score is 10.00 (1.0 in `kaggle datasets list --mine`, checked on 4 December 2026). The column descriptions were entered in the Kaggle web editor, using wording taken from the Columns table in `DATA_CARD.md`, because the Kaggle API does not apply them. No data file was changed, and no new dataset version was created.

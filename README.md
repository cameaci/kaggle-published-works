# Data Science and Research Portfolio

Public datasets, reproducible data pipelines, notebooks and independent research. Each project has its own page with the questions it asks, charts taken from its executed notebook, the code to reproduce it and an honest list of limitations. Notebooks are readable directly on GitHub, and Kaggle is an optional second home for the same work rather than a requirement.

Kaggle profile: [kaggle.com/zehrakamaci](https://www.kaggle.com/zehrakamaci)

## Projects

### Global Electricity and Economic Development

[![Real GDP against power-sector emissions for five countries](datasets/global-electricity-economic-development/figures/gdp_vs_power_emissions.png)](datasets/global-electricity-economic-development/)

An annual panel that joins Ember's electricity statistics to six World Bank development indicators: 5,287 rows for 209 countries and economies from 2000 to 2025. The starter notebook asks whether richer countries have cleaner electricity and which economies have grown while their power-sector emissions fell.

- [Project page](datasets/global-electricity-economic-development/) · [Notebook](datasets/global-electricity-economic-development/starter_notebook.ipynb) · [Data Card](datasets/global-electricity-economic-development/DATA_CARD.md)
- **Data:** the CSV is in the project folder (about 1 MB). No account needed.
- **Source and licence:** Ember and the World Bank. Data CC BY 4.0, code MIT.
- Optional: [Kaggle dataset](https://www.kaggle.com/datasets/zehrakamaci/global-electricity-economic-development) · [Kaggle notebook](https://www.kaggle.com/code/zehrakamaci/electricity-and-economic-development-starter)

### Great Britain Road Accidents (2021 to 2025)

[![Collisions by severity and year, and the share recorded through injury-based reporting](datasets/great-britain-road-accidents-2021-2025/figures/severity_and_reporting_system.png)](datasets/great-britain-road-accidents-2021-2025/)

A collision-level table of 513,801 police-reported injury collisions in Great Britain, built from the Department for Transport's STATS19 data. The starter notebook checks coverage and missing values and shows why year-on-year severity counts are not directly comparable: the share of collisions recorded through injury-based reporting rose from 49.62% in 2021 to 86.53% in 2025.

- [Project page](datasets/great-britain-road-accidents-2021-2025/) · [Notebook](datasets/great-britain-road-accidents-2021-2025/gb_road_accidents_2021_2025_starter.ipynb) · [Data Card](datasets/great-britain-road-accidents-2021-2025/DATA_CARD.md)
- **Data:** a 124 MB CSV attached to a [GitHub Release](https://github.com/cameaci/kaggle-published-works/releases/tag/gb-road-accidents-2021-2025-data-v2), with its SHA-256 hash. No account needed.
- **Source and licence:** UK Department for Transport. Open Government Licence v3.0.
- Optional: [Kaggle dataset](https://www.kaggle.com/datasets/zehrakamaci/great-britain-road-accidents-2021-2025) · [Kaggle notebook](https://www.kaggle.com/code/zehrakamaci/great-britain-road-accidents-2021-2025-starter)

### US Bank Failures & Call Reports 2001-2026

[![Failures and the number of BankFind filers by year](datasets/us-bank-failures-call-reports-2001-2026/figures/failures_and_filers_over_time.png)](datasets/us-bank-failures-call-reports-2001-2026/)

A quarterly panel of FDIC Call Report data linked to 574 recorded bank closures, with three notebooks on whether a model trained before a crisis could rank the banks that failed in 2008 and in 2023. The recent backtest rests on only 13 failed banks, and the notebooks conclude that it does not support a robust ranking of the two models.

- [Project page](datasets/us-bank-failures-call-reports-2001-2026/) · Notebooks: [1 The two crises](datasets/us-bank-failures-call-reports-2001-2026/notebooks/01_two_crises_eda.ipynb), [2 Backtests](datasets/us-bank-failures-call-reports-2001-2026/notebooks/02_crisis_backtest.ipynb), [3 Calibration and rankings](datasets/us-bank-failures-call-reports-2001-2026/notebooks/03_calibration_early_warning.ipynb) · [Data Card](datasets/us-bank-failures-call-reports-2001-2026/DATA_CARD.md)
- **Data:** the two parquet tables (70 MB and 0.6 MB) are attached to a [GitHub Release](https://github.com/cameaci/kaggle-published-works/releases/tag/us-bank-failures-fdic-data-v2), with their SHA-256 hashes. No account needed. The pipeline can also rebuild them from the FDIC's own API.
- **Source and licence:** FDIC BankFind Suite API. The FDIC's Data.gov records give US Public Domain terms that permit copying, distribution and adaptation (see [LICENSING.md](LICENSING.md)).
- Optional: [Kaggle dataset](https://www.kaggle.com/datasets/zehrakamaci/us-bank-failures-call-reports-2001-2026) · Kaggle notebooks [1](https://www.kaggle.com/code/zehrakamaci/us-bank-failures-through-fdic-call-reports), [2](https://www.kaggle.com/code/zehrakamaci/backtesting-bank-failures-in-2008-and-2023), [3](https://www.kaggle.com/code/zehrakamaci/bank-failure-risk-calibration-and-rankings)

### 30 Years of Baby Names: England & Wales

[![Six names, 1996 to 2025](datasets/baby-names-england-wales/figures/six_names_1996_2025.png)](datasets/baby-names-england-wales/)

A tidy table of first names given to live births in England and Wales from 1996 to 2025: 363,706 rows, one for each name, sex and year, from the Office for National Statistics. ONS redacts counts of 2 or fewer, so a missing name-year has no published count and is not a zero. The starter notebook charts name popularity over time, the top names of 2025 and each decade's favourites.

- [Project page](datasets/baby-names-england-wales/) · [Notebook](datasets/baby-names-england-wales/starter_notebook.ipynb) · [Data Card](datasets/baby-names-england-wales/DATA_CARD.md)
- **Data:** the CSV is in the project folder (about 12 MB), with its SHA-256 hash. No account needed.
- **Source and licence:** Office for National Statistics. Open Government Licence v3.0.
- Optional: [Kaggle dataset](https://www.kaggle.com/datasets/zehrakamaci/baby-names-england-wales) · [Kaggle notebook](https://www.kaggle.com/code/zehrakamaci/baby-names-england-and-wales-1996-2025-starter)

## Access without Kaggle

| Project | Notebook readable on GitHub | Data without a Kaggle account | Notebook ran locally |
|---|---|---|---|
| Global Electricity and Economic Development | Yes | In the repository | Yes |
| Great Britain Road Accidents | Yes | GitHub Release asset | Yes |
| US Bank Failures & Call Reports | Yes (three notebooks) | GitHub Release assets | Yes |
| 30 Years of Baby Names: England & Wales | Yes | In the repository | Yes |

"Ran locally" means the notebook was executed from a clean copy on 4 December 2026 and its printed outputs and tables matched the saved ones. Each project page gives the details.

## Standalone notebooks and research

There are no standalone notebooks or independent research papers yet. They will be listed here and kept under `notebooks/` and `research/`.

## Licensing

Each project has its own licence, set out on its page. There is no blanket licence for this repository. See [LICENSING.md](LICENSING.md).

## Reproducibility and validation

- Every dataset has build code that downloads the sources, reshapes them and runs validation checks.
- Source snapshot dates and hashes are recorded, because publishers revise historical values.
- Each dataset has a Data Card with column definitions, units, coverage and known limitations.
- Source values are copied as published, and any transformation is documented.
- Charts on the project pages are extracted unchanged from the notebooks' saved outputs.
- Each project page states its review status, because the evidence differs between projects.

The publication process is in [CONTRIBUTING.md](CONTRIBUTING.md).

## Repository layout

```
datasets/    One folder per project: README, Data Card, notebooks, figures, code
notebooks/   Standalone notebooks
research/    Independent research
```

# Kaggle Published Works

A curated collection of published Kaggle datasets, reproducible data pipelines, exploratory notebooks and independent research. Each item here has already been published on Kaggle, and the files in this repository match the published versions.

Kaggle profile: [kaggle.com/zehrakamaci](https://www.kaggle.com/zehrakamaci)

## Datasets

| Dataset | Coverage | Source | Version | Licence | Links |
|---|---|---|---|---|---|
| **Global Electricity and Economic Development**. An annual panel joining electricity generation, capacity and emissions to six World Bank development indicators. 5,287 rows and 27 columns. | 209 countries and economies, 2000 to 2025 | Ember, Yearly Electricity Data; World Bank, World Development Indicators | Kaggle v3 (data unchanged since v1) | Data CC BY 4.0; Python code MIT | [Kaggle](https://www.kaggle.com/datasets/zehrakamaci/global-electricity-economic-development) · [Folder](datasets/global-electricity-economic-development/) |
| **Great Britain Road Accidents (2021 to 2025)**. A collision-level table of police-reported injury collisions with vehicle and casualty counts. 513,801 rows and 35 columns. | Great Britain, 2021 to 2025 | UK Department for Transport, STATS19 road safety open data | Kaggle v2 | Open Government Licence v3.0 | [Kaggle](https://www.kaggle.com/datasets/zehrakamaci/great-britain-road-accidents-2021-2025) · [Folder](datasets/great-britain-road-accidents-2021-2025/) |
| **US Bank Failures & Call Reports 2001-2026**. A quarterly panel of FDIC Call Report data linked to recorded bank closures, with one-year and two-year failure labels. 714,976 rows and 47 columns. | United States and territories, quarterly reports from 2001 to 2026, 574 recorded failures | FDIC BankFind Suite API | Kaggle v2 | No formal licence from the FDIC; reuse with credit to the dataset and the FDIC | [Kaggle](https://www.kaggle.com/datasets/zehrakamaci/us-bank-failures-call-reports-2001-2026) · [Folder](datasets/us-bank-failures-call-reports-2001-2026/) |

The Great Britain CSV (about 124 MB) and the FDIC main table (about 70 MB) are hosted on Kaggle only. Their folders hold the Data Cards, build code, metadata and notebooks, with download instructions and the published SHA-256 hashes.

## Notebooks

Notebooks that belong to a dataset are kept in that dataset's folder.

| Notebook | Dataset | Version | Links |
|---|---|---|---|
| Electricity and Economic Development Starter | Global Electricity and Economic Development | v1 | [Kaggle](https://www.kaggle.com/code/zehrakamaci/electricity-and-economic-development-starter) · [File](datasets/global-electricity-economic-development/starter_notebook.ipynb) |
| Great Britain Road Accidents 2021-2025 Starter | Great Britain Road Accidents (2021 to 2025) | v2 | [Kaggle](https://www.kaggle.com/code/zehrakamaci/great-britain-road-accidents-2021-2025-starter) · [File](datasets/great-britain-road-accidents-2021-2025/gb_road_accidents_2021_2025_starter.ipynb) |
| US Bank Failures Through FDIC Call Reports | US Bank Failures & Call Reports 2001-2026 | v2 | [Kaggle](https://www.kaggle.com/code/zehrakamaci/us-bank-failures-through-fdic-call-reports) · [File](datasets/us-bank-failures-call-reports-2001-2026/notebooks/01_two_crises_eda.ipynb) |
| Backtesting Bank Failures in 2008 and 2023 | US Bank Failures & Call Reports 2001-2026 | v2 | [Kaggle](https://www.kaggle.com/code/zehrakamaci/backtesting-bank-failures-in-2008-and-2023) · [File](datasets/us-bank-failures-call-reports-2001-2026/notebooks/02_crisis_backtest.ipynb) |
| Bank Failure Risk: Calibration and Rankings | US Bank Failures & Call Reports 2001-2026 | v2 | [Kaggle](https://www.kaggle.com/code/zehrakamaci/bank-failure-risk-calibration-and-rankings) · [File](datasets/us-bank-failures-call-reports-2001-2026/notebooks/03_calibration_early_warning.ipynb) |

There are no standalone notebooks yet. They will be listed here and kept under `notebooks/`.

## Independent research

No independent research has been published yet. Published studies will be listed here and kept under `research/`.

## Data sources and licensing

Datasets are built from openly licensed sources. Redistribution rights are checked before a dataset is built, and every dataset credits its sources and keeps their licence terms. Each publication has its own licence, which is set out in its folder and on its Kaggle page. There is no blanket licence for this repository. See [LICENSING.md](LICENSING.md).

## Reproducibility and validation

- Every dataset has a build script that downloads the sources, reshapes them and runs validation checks.
- Source snapshot dates and hashes are recorded, because publishers revise historical values.
- Each dataset has a Data Card with column definitions, units, coverage and known limitations.
- Source values are copied as published. Any transformation is documented.
- Datasets are reviewed independently before publication, and the published files are checked against the reviewed originals by SHA-256 hash.

The full process is in [CONTRIBUTING.md](CONTRIBUTING.md).

## Accessing and downloading datasets

From Kaggle, using the [Kaggle command line tool](https://github.com/Kaggle/kaggle-cli) with your own credentials:

```sh
pip install kaggle
kaggle datasets download zehrakamaci/global-electricity-economic-development --unzip
kaggle datasets download zehrakamaci/great-britain-road-accidents-2021-2025 --unzip
```

From Python, using `kagglehub`:

```python
import kagglehub

path = kagglehub.dataset_download("zehrakamaci/global-electricity-economic-development")
print(path)
```

From this repository, clone it and open a dataset's folder. The electricity CSV is included. Larger files are hosted on Kaggle, and the folder's README explains how to download them.

```sh
git clone https://github.com/cameaci/kaggle-published-works.git
cd kaggle-published-works/datasets/global-electricity-economic-development
```

Check the licence and attribution terms in the folder before reusing a dataset.

## Repository layout

```
datasets/    Approved dataset releases, one folder each
notebooks/   Standalone notebooks
research/    Independent research
```

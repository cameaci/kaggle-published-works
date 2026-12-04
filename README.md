# Kaggle Published Works

A curated collection of published Kaggle datasets, reproducible data pipelines, exploratory notebooks and independent research. Each item here has already been published on Kaggle, and the files in this repository match the published versions.

Kaggle profile: [kaggle.com/zehrakamaci](https://www.kaggle.com/zehrakamaci)

## Datasets

| Dataset | Description | Links |
|---|---|---|
| Global Electricity and Economic Development | Annual panel combining Ember electricity statistics with six World Bank development indicators. 5,287 rows and 27 columns for 209 countries and economies, 2000 to 2025. | [Kaggle](https://www.kaggle.com/datasets/zehrakamaci/global-electricity-economic-development) · [Files and Data Card](datasets/global-electricity-economic-development/) · [Original repository](https://github.com/cameaci/global-electricity-economic-development) |

## Notebooks

| Notebook | Dataset | Links |
|---|---|---|
| Electricity and Economic Development Starter | Global Electricity and Economic Development | [Kaggle](https://www.kaggle.com/code/zehrakamaci/electricity-and-economic-development-starter) · [Notebook file](datasets/global-electricity-economic-development/starter_notebook.ipynb) |

## Independent research

No independent research has been published yet. Published studies will be listed here and kept under `research/`.

## Data sources and licensing

Datasets are built from openly licensed sources. Redistribution rights are checked before a dataset is built, and every dataset credits its sources and keeps their licence terms. Each publication has its own licence, which is set out in its folder and on its Kaggle page. There is no blanket licence for this repository. See [LICENSING.md](LICENSING.md).

## Reproducibility and validation

- Every dataset has a build script that downloads the sources, reshapes them and runs validation checks.
- Source snapshot dates are recorded, because publishers revise historical values.
- Each dataset has a Data Card with column definitions, units, coverage and known limitations.
- Source values are copied as published. Any transformation is documented.
- Datasets are reviewed independently before publication, and the published files are checked against the reviewed originals by SHA-256 hash.

The full process is in [CONTRIBUTING.md](CONTRIBUTING.md).

## Accessing and downloading datasets

From Kaggle, using the [Kaggle command line tool](https://github.com/Kaggle/kaggle-cli) with your own credentials:

```sh
pip install kaggle
kaggle datasets download zehrakamaci/global-electricity-economic-development --unzip
```

From Python, using `kagglehub`:

```python
import kagglehub

path = kagglehub.dataset_download("zehrakamaci/global-electricity-economic-development")
print(path)
```

From this repository, clone it and open the dataset's folder:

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

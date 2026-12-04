# US Bank Failures & Call Reports 2001-2026

A quarterly panel of FDIC Call Report data for every institution in the FDIC BankFind Suite, linked to the bank closures the FDIC has recorded, with one-year and two-year closure labels where they can be observed. Three companion notebooks study bank failure prediction across the 2008 crisis and the 2023 failures.

- Kaggle dataset: [US Bank Failures & Call Reports 2001-2026](https://www.kaggle.com/datasets/zehrakamaci/us-bank-failures-call-reports-2001-2026) (version 2)
- Notebooks on Kaggle:
  1. [US Bank Failures Through FDIC Call Reports](https://www.kaggle.com/code/zehrakamaci/us-bank-failures-through-fdic-call-reports)
  2. [Backtesting Bank Failures in 2008 and 2023](https://www.kaggle.com/code/zehrakamaci/backtesting-bank-failures-in-2008-and-2023)
  3. [Bank Failure Risk: Calibration and Rankings](https://www.kaggle.com/code/zehrakamaci/bank-failure-risk-calibration-and-rankings)

## Overview

The panel supports a retrospective study of bank failure prediction across two very different crises: the 2008 to 2011 wave, with hundreds of small banks and bad loans, and 2023, with few failures but Silicon Valley Bank, Signature and First Republic among them. It is useful for early-warning and credit-risk models with out-of-time validation, for comparing credit-driven and funding-driven failures, and for practising panel-data methods such as overlapping labels, censoring, exits without failure and revised data.

| | |
|---|---|
| Main table | `fact_bank_quarter.parquet`: 714,976 rows, 47 columns, 11,249 institutions (CERTs) |
| Institution table | `dim_bank.parquet`: 27,838 institutions, 15 columns |
| Report dates | 31 March 2001 to 30 September 2026, quarterly |
| Geography | United States and territories (56 state and territory codes) |
| Failures | 574 FDIC-recorded closures between 2 February 2001 and 17 July 2026 |
| Labels | `fail_within_4q` and `fail_within_8q`. 40,526 rows have a null one-year label. |

## Data source

Data come from the FDIC BankFind Suite API (institutions, financials and failures endpoints), pulled in November 2026. Call Report dollar figures are in thousands of US dollars. The FDIC does not endorse this derived panel.

## Method in brief

- A quarter's report is assumed to be public 45 days after quarter end, because actual filing dates are not recorded.
- `fail_within_4q` is 1 if the FDIC recorded a closure within 365 days after that date, and 0 if no closure is recorded and the bank kept filing until close to the end of the window. It is left empty when the answer is not knowable: the bank had already failed, the window runs past the end of the data, or the bank stopped filing without failing.
- Only closures recorded as failures count. The 13 open-bank assistance cases from 2008 and 2009 are kept separately.
- The build stops if it meets an unknown resolution type. Fifteen regression tests on small synthetic panels check the 45-day boundary, exits without failure, censoring, assistance cases and leakage between training and test periods.

The [Data Card](DATA_CARD.md) has the full label definition, column dictionary and version history.

## What the published notebooks report

These results are stated in the Kaggle notebooks and are not new analyses.

- Trained only on outcomes settled before 2008, a logistic regression and a LightGBM both rank the 2008 failures well on the 2026 data: ROC-AUC 0.951 and 0.955, average precision 0.35 and 0.37, from 23 failed banks. The intervals for the differences include zero, so the models cannot be separated.
- On the recent backtest there are only 13 failed banks and 35 positive bank-quarters. The average precision gap between the models is 0.099 as published. It narrows to 0.055 when reported non-CBLR tier 1 risk-based zeros are treated as missing. The notebooks conclude that these results do not support a robust ranking of the two models.
- The Data Card counts 574 recorded failures from 2001 to 2026, including 389 in 2009 to 2011 and 13 in 2023 to 2026.

## Files

| File | Contents |
|---|---|
| `DATA_CARD.md` | The published dataset description: column dictionary, label rules, limitations and version history |
| `dim_bank.parquet` | Institution table (about 0.6 MB) |
| `notebooks/` | The three published notebooks, with saved outputs |
| `pipeline/` | The builder (`build_panel.py`, `fdic_client.py`, `schema.py`), the modelling helper and the 15 regression tests |
| `dataset-metadata.json` | The metadata submitted to Kaggle |
| Kaggle: `fact_bank_quarter.parquet` | Main panel table, about 70 MB. Hosted on Kaggle only. |

Published SHA-256 hashes (version 2):

```
2b975c5d41b0c0036689ae199581e99cc97a978e6556d28fe3bb1c6c9d6b08c4  fact_bank_quarter.parquet
25e0c5ffd65595ab1c2d75aa960da46f21a7207c3a97977542d6a963499a4b52  dim_bank.parquet
```

## Downloading the data

Use the [Kaggle command line tool](https://github.com/Kaggle/kaggle-cli) with your own credentials:

```sh
pip install kaggle
kaggle datasets download zehrakamaci/us-bank-failures-call-reports-2001-2026 --unzip
shasum -a 256 fact_bank_quarter.parquet dim_bank.parquet
```

Or from Python:

```python
import kagglehub

path = kagglehub.dataset_download("zehrakamaci/us-bank-failures-call-reports-2001-2026")
print(path)
```

## Usage example

Join the two tables on `cert` with a left join. An inner join silently drops the 7,101 rows that have no institution record.

```python
import pandas as pd

fact = pd.read_parquet("fact_bank_quarter.parquet")
dim = pd.read_parquet("dim_bank.parquet")
panel = fact.merge(dim[["cert", "institution_name"]], on="cert", how="left")

# For a fair test set, keep labelled, fully observed rows
test = panel[panel["fail_within_4q"].notna() & (panel["right_censored_4q"] == 0)]
print(test["fail_within_4q"].mean())
```

## Reproducing the build

The builder pulls the FDIC endpoints, stores selected fields and builds both tables. It writes under `~/KaggleData/finance/opp08_fdic` and needs `pandas`, `numpy`, `pyarrow` and network access. BankFind serves the latest revised reports, so a new pull can differ from this November 2026 snapshot. To run the tests from this folder:

```sh
cd pipeline
python -m pytest projects/finance_opp08_fdic/tests
```

## Important limitations

These come from the Data Card. Read it before modelling.

- **Retrospective data.** BankFind holds the latest revised version of each report, so some figures include later corrections. Reports are assumed public 45 days after quarter end.
- **Population.** The rows cover every BankFind financial-report filer linked to FDIC-recorded closures, not only insured banks. 7,101 rows from 164 CERTs have no record in `dim_bank.parquet`.
- **Community bank leverage ratio (CBLR).** For banks that elected the CBLR from 2020, the three risk-based capital ratios are stored as missing (47,348 rows). Version 1 stored a placeholder 0.0 there.
- **Unverified zeros.** Outside the CBLR group, reported zeros are kept as published: 8,412 for tier 1 risk-based, 2,926 for CET1 and 1,851 for total risk-based capital. The Data Card does not claim that each is a genuine reported value, and results can be sensitive to how they are handled.
- **Extreme ratios.** Ratios with near-zero denominators can be extreme, for example `roe` from -354,658% to +58,437%. Clip or winsorise using training data only.
- **Dependence and leakage.** Rows from the same bank are strongly correlated, so split by time or bank. Keep failure and assistance dates, targets, exit and censoring flags and the last filing date out of the feature matrix.
- **Few recent failures.** The 2023 to 2026 backtest has 13 failed banks, so its pooled metrics are uncertain.

## Licence and attribution

The FDIC makes this data publicly available but does not publish a formal licence for it. The panel structure, cleaning and labels may be used, shared and adapted for any purpose, including commercially, with credit to this dataset and the FDIC. Credit line: Federal Deposit Insurance Corporation (FDIC), BankFind Suite API (Institutions, Financials and Failures).

No licence is declared for the code in `pipeline/` or for the notebooks, so the owner reserves rights in them. See [LICENSING.md](../../LICENSING.md).

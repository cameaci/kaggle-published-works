# US Bank Failures & Call Reports 2001-2026

A quarterly panel of FDIC Call Report data for every institution in the FDIC BankFind Suite, linked to the bank closures the FDIC has recorded, with one-year and two-year closure labels where they can be observed. Three notebooks use it to ask whether a model trained before a banking crisis could rank the banks that failed during it, across the 2008 crisis and the 2023 failures.

The notebooks, charts, pipeline code and Data Card are all in this folder and can be read on GitHub. The two data tables are GitHub Release downloads (see [Data access](#data-access)), so the notebooks run without a Kaggle account.

![Failures and the number of BankFind filers by year](figures/failures_and_filers_over_time.png)

## Overview

| | |
|---|---|
| Main table | `fact_bank_quarter.parquet`: 714,976 rows, 47 columns, 11,249 institutions (CERTs) |
| Institution table | `dim_bank.parquet`: 27,838 institutions, 15 columns |
| Report dates | 31 March 2001 to 30 September 2026, quarterly |
| Geography | United States and territories (56 state and territory codes) |
| Failures | 574 FDIC-recorded closures between 2 February 2001 and 17 July 2026 |
| Labels | `fail_within_4q` and `fail_within_8q`. 40,526 rows have a null one-year label. |
| Snapshot | FDIC BankFind data pulled in November 2026 |

## Questions

1. **The two crises.** How do the 2008 to 2011 wave (hundreds of mostly small banks with bad loans) and the 2023 failures (few, but three banks above \$100bn of assets) look in the Call Reports? ([notebook 1](notebooks/01_two_crises_eda.ipynb))
2. **Backtests.** Can a logistic regression or a LightGBM model trained only on outcomes settled before a crisis rank the banks that fail during it? ([notebook 2](notebooks/02_crisis_backtest.ipynb))
3. **Probabilities and rankings.** Are the predicted probabilities right when the failure rate shifts by a factor of about forty, and where did each 2023 to 2026 failure rank beforehand? ([notebook 3](notebooks/03_calibration_early_warning.ipynb))

## Selected findings from the notebooks

These are the notebooks' own stated results. Notebook 1 is descriptive, and the others are retrospective model backtests.

![The 2023 wave had few failures but far larger banks](figures/two_crises_failures_and_bank_size.png)

- **Scale of the two waves.** 2009 to 2011 has 389 failures and 2023 to 2026 has 13. The number of institutions filing reports fell from about 10,000 to about 4,400, and only a small part of that fall is failures.
- **Credit crisis against funding stress.** In 2008 to 2010 failed banks are clear in hindsight: median noncurrent loans of about 11% of loans (about 1.3% for survivors), negative ROA and leverage below 5%. In the 2022Q4 to 2025Q3 window the failure-labelled observations are much less clearly distinguished (noncurrent loans 1.8% against 0.3%, leverage 8.5% against 10.6%), and uninsured deposits are lower for the failed group.
- **Ranking in the 2008 backtest.** Trained on outcomes settled before 2008, both models rank the 2008 failures well on the 2026 data: ROC-AUC 0.951 for the logistic regression and 0.955 for LightGBM, average precision 0.35 and 0.37, learned from 23 failed banks. The intervals for the differences include zero, so the models cannot be separated.
- **The 2023 backtest is thin.** There are only 13 failed banks and 35 positive bank-quarters, including 8 CBLR rows. The average precision gap between the models is 0.099 as published, and it narrows to 0.055 when reported non-CBLR tier 1 zeros are treated as missing. The notebooks conclude that these results do not support a robust ranking of the two models.

![ROC-AUC and average precision with bank-clustered intervals](figures/backtest_roc_ap_intervals.png)

![Share of failure quarters caught against watchlist size](figures/watchlist_recall.png)

- **Watchlists.** At a 1% quarterly review share the two models catch 30% and 31% of failure quarters, and at 10% they catch 90% and 91%.
- **Calibration.** The raw GFC LightGBM curve sits above the diagonal in every decile (4 to 24 times, depending on the decile), so every group of banks failed more often than predicted. In the 2023 panel four of the ten deciles had no failures, and in the other six the raw curve is between 1.7 and 4.8 times above the diagonal. With 35 failure rows each point rests on very few failures, so exact values should not be over-read.

![Reliability by decile for the GFC and 2023 backtests](figures/reliability_deciles.png)

- **Where the 2023 failures ranked.** Three quarters before their last report, Silicon Valley Bank and Signature sat at about the 80th and 88th percentile, and a year before it at the 82nd and 94th. Neither bank was ever in the top 5%.

## Method in brief

- A quarter's report is assumed to be public 45 days after quarter end, because actual filing dates are not recorded.
- `fail_within_4q` is 1 if the FDIC recorded a closure within 365 days after that date, and 0 if no closure is recorded and the bank kept filing until close to the end of the window. It is left empty when the answer is not knowable: the bank had already failed, the window runs past the end of the data, or the bank stopped filing without failing.
- Only closures recorded as failures count. The 13 open-bank assistance cases from 2008 and 2009 are kept separately.
- Models are fitted only on outcomes settled before the test period, and the logistic regression clips its continuous ratio predictors at quantiles taken from its own fitting rows.
- The build stops if it meets an unknown resolution type. Fifteen regression tests on small synthetic panels check the 45-day boundary, exits without failure, censoring, assistance cases and leakage between training and test periods.

The [Data Card](DATA_CARD.md) has the full label definition, column dictionary and version history.

## Files

| Path | Contents |
|---|---|
| [`DATA_CARD.md`](DATA_CARD.md) | The published dataset description: column dictionary, label rules, limitations and version history |
| [`notebooks/`](notebooks/) | The three notebooks with saved outputs, readable directly on GitHub |
| [`figures/`](figures/) | Charts extracted unchanged from the notebooks' saved outputs |
| [`pipeline/`](pipeline/) | The builder (`build_panel.py`, `fdic_client.py`, `schema.py`), the modelling helper and the 15 regression tests |
| [`requirements.txt`](requirements.txt) | Python packages for the notebooks and the pipeline |
| Release assets: `fact_bank_quarter.parquet`, `dim_bank.parquet` | The two data tables |
| [`dataset-metadata.json`](dataset-metadata.json) | The metadata submitted to Kaggle |

On 4 December 2026 one sentence in Notebook 1 that said the pipeline code was not published was changed to link to `pipeline/` here. Nothing else in the notebook changed: code cells, saved outputs and metadata are byte-identical to the previous copy. New SHA-256 of `notebooks/01_two_crises_eda.ipynb`: `ea91418dbdf2087541a52354ce276de9287f617732adfafff2966fc145846044` (was `5099b537…`). The Kaggle copy received the same source as version 3.

## Data access

No account or credentials are needed. The two tables are too large to commit, so they are attached to a versioned [GitHub Release](https://github.com/cameaci/kaggle-published-works/releases/tag/us-bank-failures-fdic-data-v2). Their SHA-256 hashes match the tables published on Kaggle and the ones the notebooks were saved with:

```
2b975c5d41b0c0036689ae199581e99cc97a978e6556d28fe3bb1c6c9d6b08c4  fact_bank_quarter.parquet  (69,851,462 bytes)
25e0c5ffd65595ab1c2d75aa960da46f21a7207c3a97977542d6a963499a4b52  dim_bank.parquet  (605,881 bytes)
```

```sh
git clone https://github.com/cameaci/kaggle-published-works.git
cd kaggle-published-works/datasets/us-bank-failures-call-reports-2001-2026
mkdir -p notebooks/data && cd notebooks/data
for f in fact_bank_quarter dim_bank; do
  curl -L -O https://github.com/cameaci/kaggle-published-works/releases/download/us-bank-failures-fdic-data-v2/$f.parquet
done
shasum -a 256 *.parquet    # compare with the hashes above
cd ../..
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cd notebooks && jupyter lab
```

The downloaded files are ignored by Git.

**Why redistribution is permitted.** The FDIC publishes its BankFind data in the Data.gov catalogue under the US Public Domain label. Four FDIC records (Bank Failures and Assistance Data, Institution Financial and Regulatory Data, FDIC Banking Demographic and Headquarter Locations, and FDIC Institutions Name and Location) each state that the distribution "may be copied, published, distributed, transmitted, cited, and adapted consistent with the stated license" and list the use restriction as "Unrestricted". They are linked in [LICENSING.md](../../LICENSING.md). The pipeline pulls three endpoints:

| Endpoint used | Covered by |
|---|---|
| `failures` | The failures record lists `https://api.fdic.gov/banks/failures` itself |
| `institutions` | The demographic and headquarter locations record lists `https://api.fdic.gov/banks/institutions/` itself |
| `financials` | The Institution Financial and Regulatory Data record (US Public Domain, "Unrestricted"). Its only distribution is the BankFind Financial Reports page, not this API URL; the FDIC's own documentation links the two (see below) |

For `financials`, the direct evidence and the inference are separate:

- **Direct.** The Data.gov record carries the US Public Domain label, "Unrestricted" use and the copy/adapt statement; its distribution is `banks.data.fdic.gov/bankfind-suite/financialreporting/report`. All 26 fields the pipeline requests from `financials` (`CERT`, `REPDTE`, `ASSET` … `NETINC`, listed in `pipeline/projects/finance_opp08_fdic/schema.py`) are defined in the FDIC's official API dictionary for that endpoint ([`risview_properties.yaml`](https://api.fdic.gov/banks/docs/risview_properties.yaml)). 25 of them also appear by the same code in the FDIC's [All Financial Reports](https://api.fdic.gov/banks/docs/All%20Financial%20Reports.xlsx) workbook, whose sheets follow the BankFind Financial Reports sections and include a "Reference-API Variables" sheet; `DEPUNINS` appears only in the API dictionary. `api.fdic.gov/banks/financials` and the `banks.data.fdic.gov/api/financials` address used by the pipeline return the same index.
- **Inference.** That the record's Public Domain terms extend to the API delivery of the same variables. No FDIC or Data.gov page states this in so many words, and the API documentation carries no licence field of its own.

The records and documentation were read on 4 December 2026. Credit the FDIC when you reuse the tables. The FDIC does not endorse this derived panel.

**Rebuild from the FDIC API instead.** The pipeline in `pipeline/` pulls the three endpoints (no key is needed) and rebuilds both tables:

```sh
cd pipeline
python - <<'EOF'
from pathlib import Path
from projects.finance_opp08_fdic.build_panel import build_and_save_panel

build_and_save_panel(Path("../data"), Path("../data/data_manifest.json"), pull_if_missing=True)
EOF
```

This writes `data/processed/fact_bank_quarter.parquet` and `data/processed/dim_bank.parquet`. The builder is the one that produced the published tables, but this exact command was not re-run when this page was prepared. The FDIC serves the latest revised reports, so a new pull will differ from the November 2026 snapshot that the notebooks' saved numbers describe. Copy the two files from `data/processed/` into `notebooks/data/` to use them with the notebooks.

**Kaggle alternative.** `kaggle datasets download zehrakamaci/us-bank-failures-call-reports-2001-2026 --unzip` fetches the same files.

## Run the notebooks

The notebooks look for the two parquet files in a `data` folder inside the directory Jupyter is started from, which is `notebooks/data` here. To use another folder, set `FDIC_PANEL_DIR` to the folder that holds both files, then start Jupyter from `notebooks/`:

```sh
cd notebooks
FDIC_PANEL_DIR=/path/to/folder/with/parquet/files jupyter lab
```

Checked on 4 December 2026, using tables whose hashes match the release assets: all three notebooks ran from clean copies with no errors. Every printed output and table matched the saved outputs, apart from the scikit-learn version line (the saved run used 1.6.1, this check used 1.9.1) and internal object addresses. They produced the same number of figures. Running notebooks 2 and 3 took about two minutes each. To run the pipeline's tests:

```sh
cd pipeline
python -m pytest projects/finance_opp08_fdic/tests
```

## Important limitations

These come from the Data Card. Read it before modelling.

- **Retrospective data.** BankFind holds the latest revised version of each report, so some figures include later corrections. Reports are assumed public 45 days after quarter end.
- **Population.** The rows cover every BankFind financial-report filer linked to FDIC-recorded closures, not only insured banks. 7,101 rows from 164 CERTs have no record in `dim_bank.parquet`, so use a left join.
- **Community bank leverage ratio (CBLR).** For banks that elected the CBLR from 2020, the three risk-based capital ratios are stored as missing (47,348 rows). Version 1 stored a placeholder 0.0 there.
- **Unverified zeros.** Outside the CBLR group, reported zeros are kept as published: 8,412 for tier 1 risk-based, 2,926 for CET1 and 1,851 for total risk-based capital. They are not verified as genuine, and the recent backtest's ranking is sensitive to how they are handled.
- **Extreme ratios.** Ratios with near-zero denominators can be extreme, for example `roe` from -354,658% to +58,437%. Clip or winsorise using training data only.
- **Dependence and leakage.** Rows from the same bank are strongly correlated, so split by time or bank. Keep failure and assistance dates, targets, exit and censoring flags and the last filing date out of the feature matrix.
- **Few recent failures.** The 2023 to 2026 backtest has 13 failed banks, so its pooled metrics are uncertain.
- **CBLR as a model signal.** In the recent logit the CBLR flag carries a coefficient of about -1.70 in raw log-odds. This is a model dependency tied to the reporting regime, not a causal effect.

## Review status

Version 2 corrected two problems found by a post-publication audit: CBLR zero placeholders stored instead of missing values, and unclipped ratio outliers in the logistic regression. A targeted independent verification of that repair passed the sentinel handling, training-only preprocessing and reliability-plot checks. It also found two wording errors, which were corrected afterwards. On 4 December 2026 a final scoped independent recheck (Codex, not an author of the repair) passed all four corrected points: the percentile timing, the interpretation of non-CBLR zeros, the average-precision sensitivity and the conclusions drawn from them. It refitted only the recent logit and LightGBM models, with and without the zeros, and reproduced the AP gap at full precision: 0.0987 with reported zeros and 0.0552 with them treated as missing (shown as 0.099 and 0.055 in notebook 2). It used scikit-learn 1.9.1 rather than the 1.6.1 used for the saved outputs; the values matched at displayed precision. What the individual zeros mean is still unresolved, as the notebooks and Data Card say. As part of preparing this repository, the published zero counts and the zero-as-missing sensitivity (0.099 narrowing to 0.055) were reproduced from the published tables.

## Licence and attribution

Source: Federal Deposit Insurance Corporation (FDIC), BankFind Suite API (Institutions, Financials and Failures). Call Report dollar figures are in thousands of US dollars. The FDIC does not endorse this derived panel.

The FDIC's records on Data.gov give the source data US Public Domain terms, with copying, distribution and adaptation permitted (see [Data access](#data-access) and [LICENSING.md](../../LICENSING.md)). The panel structure, cleaning and labels may be used, shared and adapted for any purpose, including commercially, with credit to this dataset and the FDIC. The Kaggle page lists the licence as "Other" and gives the same statement.

No licence is declared for the code in `pipeline/` or for the notebooks, so the owner reserves rights in them. See [LICENSING.md](../../LICENSING.md).

## Optional Kaggle publication

The same dataset and notebooks are also on Kaggle: [dataset](https://www.kaggle.com/datasets/zehrakamaci/us-bank-failures-call-reports-2001-2026) · notebooks [1](https://www.kaggle.com/code/zehrakamaci/us-bank-failures-through-fdic-call-reports), [2](https://www.kaggle.com/code/zehrakamaci/backtesting-bank-failures-in-2008-and-2023) and [3](https://www.kaggle.com/code/zehrakamaci/bank-failure-risk-calibration-and-rankings).

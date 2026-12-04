# US Bank Failures & Call Reports 2001-2026: Data Card

This is the dataset description published on the Kaggle dataset page (version 2), reproduced without changes. Sections follow the original order.

Quarterly Call Report data for every institution that filed financial reports in the FDIC BankFind Suite from 2001 to 2026, linked to the bank closures the FDIC has recorded. A one-year closure label is supplied where observable; 40,526 rows have a null label.

The panel supports a retrospective study of bank failure prediction across two very different crises: the 2008-2011 wave (hundreds of small banks with bad loans) and 2023 (few failures, but Silicon Valley Bank, Signature and First Republic among them).

## What it is useful for

- Early-warning and credit-risk models with out-of-time validation across two very different crises.
- Comparing the 2008 credit crisis with the funding-driven failures of 2023.
- Practising panel-data methods: overlapping labels, censoring, exits without failure and revised data.

## Companion notebooks

1. [US Bank Failures Through FDIC Call Reports](https://www.kaggle.com/code/zehrakamaci/us-bank-failures-through-fdic-call-reports): the two crises in the data, how the panel was built, and the coverage check.
2. [Backtesting Bank Failures in 2008 and 2023](https://www.kaggle.com/code/zehrakamaci/backtesting-bank-failures-in-2008-and-2023): out-of-time backtests of a logit and a LightGBM, bank-clustered confidence intervals, and what drives the scores.
3. [Bank Failure Risk: Calibration and Rankings](https://www.kaggle.com/code/zehrakamaci/bank-failure-risk-calibration-and-rankings): calibration under a forty-fold change in the failure rate, and where each 2023–2026 failure ranked before closing.

## Limitations

- **Retrospective data.** The panel is a November 2026 download. BankFind holds the latest revised version of each report, so some figures include later corrections; for example, several banks restated their end-2022 uninsured deposits after FDIC guidance in July 2023. Reports are assumed to be public 45 days after quarter end, as actual filing dates are not recorded.
- **Population.** The rows cover every BankFind financial-report filer linked to FDIC-recorded closures, not only insured banks. 7,101 rows from 164 CERTs have no record in `dim_bank.parquet` (at least one is an uninsured trust company): 6,514 are labelled 0, 587 have no label and none is labelled 1.

## Coverage

- **Geography:** United States, including territories (56 state and territory codes).
- **Report dates:** 2001-03-31 to 2026-09-30, quarterly.
- **Failures:** 574 FDIC-recorded closures between 2001-02-02 and 2026-07-17.

## Files

**fact_bank_quarter.parquet**: one row per institution per quarter, 714,976 rows, 11,249 CERTs, 2001Q1 to 2026Q3. Balance sheet levels, the usual supervisory ratios (capital, bad loans, earnings, funding, growth) and the labels.

**dim_bank.parquet**: one row per institution in the BankFind institutions file (27,838, including banks that closed before 2001). Name, charter class, state, failure date, open-bank assistance date and FDIC's estimated loss.

Join on `cert` (FDIC certificate number) with a **left join** from `fact_bank_quarter`. An inner join silently drops the 7,101 unmatched rows.

## How the panel was built

A small Python pipeline pulls three BankFind endpoints (institutions, financials, failures) read-only, stores selected fields in one institutions file, one failures file and annual financials files; it does not preserve verbatim API responses, and builds the two tables. A closure counts as a failure only when the FDIC records it as `RESTYPE = FAILURE`, and an unknown resolution type stops the build. Fifteen regression tests on small synthetic panels check the 45-day boundary (a closure on day 44 gives no label, one on day 46 a positive), exits without failure, right-censoring, assistance cases and leakage between training and test periods. Notebook 1 shows the label code and one of the tests.

## How the label works

- A quarter's report is assumed to be public 45 days after quarter end (`public_available_date`), since banks file with a delay.
- `fail_within_4q` = 1 if the FDIC recorded a closure of the institution within 365 days after that date. 0 means no closure is recorded for that CERT within the year and it kept filing until close to the end of it (within 135 days).
- It is left empty when the answer isn't knowable: the bank had already failed, the year runs past the end of the data (`right_censored_4q`), or the bank stopped filing without failing (`exited_merger_within_4q`; the data doesn't record the reason). Exits are flagged so you can treat them however you like.
- One exception: near the end of the data a row is still 1 if the failure has already happened, even though its window isn't complete. For a fair test set, also keep `right_censored_4q == 0`.
- Only real closures count as failures. The 13 open-bank assistance cases from 2008-2009 are kept separately (`assistance_date`, `assisted_within_4q`).
- `fail_within_8q` is the same with a two-year window.

574 recorded failures fall in 2001-2026. 2009-2011 alone has 389, and 2023-2026 has 13.

## Things to know

- Dollar amounts are in thousands of USD, as reported by the FDIC. Ratios like `roa` or `tier1_leverage_ratio` are in percent.
- `cet1_ratio` is mostly empty before 2015, when the ratio came in with Basel III (zeros before that were replaced with NaN).
- Deposit shares outside 0-1 (146 rows) are reporting errors and set to NaN.
- Missing values are left as NaN, never filled with 0.
- **Community bank leverage ratio (CBLR).** Banks that elected the CBLR from 2020 do not report risk-based capital ratios. BankFind returns a literal 0.0 for them, which is a non-reporting placeholder rather than a 0% ratio, so `tier1_rbc_ratio`, `cet1_ratio` and `total_rbc_ratio` are stored as NaN when `cblr_elected_flag` = 1 (47,348 rows). Outside CBLR, reported zeros are retained: 8,412 for the tier 1 risk-based ratio, 2,926 for CET1 and 1,851 for the total risk-based ratio. Of 8,412 non-CBLR rows with a zero tier 1 risk-based capital ratio, 6,245 (74.2%) have no institution-table match and 6,565 (78.0%) record zero deposits. These groups overlap; this does not establish that every zero is a non-reporting code. The original reported values are retained. The missing tier 1 ratio and CBLR flag identify the same rows in this snapshot. In the recent backtest, the fitted logit assigns the flag a coefficient of about −1.70 in raw log-odds, holding other predictors fixed. This is a model dependency associated with the reporting regime, not a causal effect.
- Ratios built from near-zero denominators can be extreme (for example `roe` from -354,658% to +58,437% and `efficiency_ratio` up to 292,800%). Clip or winsorise them using training data only before fitting scale-sensitive models.
- Rows from the same bank are strongly correlated. If you split train/test, split by time or by bank, not by row.

The modelling notebooks use 22 report-based predictors. Keep failure and assistance dates, targets, exit and censoring flags, and the last observed filing date out of the feature matrix. Institution status, state and charter class describe the November 2026 snapshot. Computed balance-sheet shares and growth rates are proportions (0.10 means 10%); reported capital and earnings ratios are percentages (10 means 10%).

## Source and licence

Data from the FDIC BankFind Suite API (institutions, financials and failures endpoints), pulled in November 2026. The FDIC makes this data publicly available but does not publish a formal licence for it. The panel structure, cleaning and labels may be used, shared and adapted for any purpose, including commercially, with credit to this dataset and the FDIC.

## Column dictionary

### fact_bank_quarter.parquet (47 columns)

| Column | Definition |
| --- | --- |
| `cert` | FDIC certificate number. Together with repdte it identifies one row. Left join to dim_bank on cert to retain all filers, including 164 unmatched certificates. |
| `repdte` | Quarter-end date of the Call Report. The assumed public availability date is 45 days later. |
| `year` | Year of repdte |
| `quarter` | Quarter of repdte (1-4) |
| `public_available_date` | repdte + 45 days: assumed date the report became public (actual filing dates are not in the data) |
| `charter_class` | FDIC charter class in the institution snapshot. Historical quarters inherit this value. |
| `state` | State or territory code in the institution snapshot. Historical quarters inherit this value. |
| `large_bank_flag` | 1 if total assets >= $1bn |
| `asset_k` | Total assets, thousands USD |
| `dep_k` | Total deposits, thousands USD |
| `depunins_k` | Estimated uninsured deposits, thousands USD, as held by BankFind in Nov 2026 (may include later amendments) |
| `eq_k` | Total equity capital, thousands USD |
| `log_asset` | Natural logarithm of one plus total assets in thousands of US dollars. Negative inputs are set to zero before taking the logarithm. |
| `equity_to_assets` | Equity / total assets, as a proportion. Missing for a non-positive denominator. |
| `tier1_leverage_ratio` | Tier 1 leverage ratio, % |
| `tier1_rbc_ratio` | Tier 1 risk-based capital ratio, %. Missing for banks using the community bank leverage ratio (`cblr_elected_flag` = 1), which do not report it. |
| `cet1_ratio` | Common equity Tier 1 capital ratio, in per cent. Reported zeros before the first quarter of 2015 are treated as missing. Missing for banks using the community bank leverage ratio (`cblr_elected_flag` = 1). |
| `total_rbc_ratio` | Total risk-based capital ratio, %. Missing for banks using the community bank leverage ratio (`cblr_elected_flag` = 1), which do not report it. |
| `noncurrent_loans_ratio` | Noncurrent loans / total loans, % |
| `past_due_90_to_assets` | FDIC P9ASSET (assets past due 90 days or more) divided by total assets, as a proportion. |
| `nonaccrual_to_assets` | Nonaccrual assets / assets, as a proportion. Missing for a non-positive denominator. |
| `loans_to_assets` | Net loans / assets, as a proportion. Missing for a non-positive denominator. |
| `securities_to_assets` | Securities / assets, as a proportion. Missing for a non-positive denominator. |
| `cash_to_assets` | Cash and balances due / assets, as a proportion. Missing for a non-positive denominator. |
| `roa` | Return on assets, % (annualised) |
| `roe` | Return on equity, % (annualised) |
| `nim` | Net interest margin, % |
| `efficiency_ratio` | Efficiency ratio, % |
| `uninsured_deposit_share` | Uninsured deposits / total deposits, as a proportion. Missing for a non-positive denominator. Shares outside 0–1 are also set to missing. |
| `noncore_deposit_share` | (Deposits - core deposits) / deposits, as a proportion. Missing for a non-positive denominator. Shares outside 0–1 are also set to missing. |
| `cash_to_uninsured_dep` | Cash / uninsured deposits, as a proportion. Missing for a non-positive denominator. |
| `qoq_asset_growth` | Proportional change in total assets from the same filer’s previous report (80–100 days earlier). Missing for an invalid lag or non-positive base. Values are clipped to [−1, 5]. |
| `yoy_deposit_growth` | Proportional change in deposits from the same filer’s fourth preceding report (355–375 days earlier). Missing for an invalid lag or non-positive base. Values are clipped to [−1, 5]. |
| `yoy_loan_growth` | Proportional change in net loans from the same filer’s fourth preceding report (355–375 days earlier). Missing for an invalid lag or non-positive base. Values are clipped to [−1, 5]. |
| `cblr_elected_flag` | 1 if the bank uses the community bank leverage ratio (2020+). Such banks do not report risk-based capital ratios, which are missing. |
| `depunins_missing_flag` | 1 if estimated uninsured deposits are missing. A missing amount is never treated as a reported zero. |
| `failure_date` | Retained FDIC closure date for this certificate. Missing when no closure was matched. Outcome information. |
| `bank_last_repdte` | Last observed Call Report quarter end for this certificate across the full panel. Used to identify exits. Exclude from predictors. |
| `already_failed_by_pub_date` | 1 if the retained closure date falls on or before the assumed public date. Exclude this row as a prediction origin. |
| `exited_merger_within_4q` | Exit proxy for a complete 365-day window with no closure and a live origin. The last filing is before the final panel quarter and more than 135 days before the horizon ends. The reason for exit is unknown. Exclude from predictors. |
| `right_censored_4q` | 1 if day 365 after the assumed public date exceeds the observation cutoff. Used for evaluation, never as a predictor. |
| `assisted_within_4q` | 1 if the retained FDIC open-bank assistance date falls after the assumed public date and up to day 365 inclusive. A separate outcome from closure. |
| `fail_within_4q` | Outcome. 1 for a recorded closure after the assumed public date and up to day 365 inclusive, even in an incomplete window. 0 for an observable non-failure. Null for prior failure, an early exit or incomplete follow-up without observed closure. |
| `exited_merger_within_8q` | Exit proxy for a complete 730-day window with no closure and a live origin. The last filing is before the final panel quarter and more than 135 days before the horizon ends. The reason for exit is unknown. Exclude from predictors. |
| `right_censored_8q` | 1 if day 730 after the assumed public date exceeds the observation cutoff. Used for evaluation, never as a predictor. |
| `assisted_within_8q` | 1 if the retained FDIC open-bank assistance date falls after the assumed public date and up to day 730 inclusive. A separate outcome from closure. |
| `fail_within_8q` | Outcome. 1 for a recorded closure after the assumed public date and up to day 730 inclusive, even in an incomplete window. 0 for an observable non-failure. Null for prior failure, an early exit or incomplete follow-up without observed closure. |

### dim_bank.parquet (15 columns)

| Column | Definition |
| --- | --- |
| `cert` | FDIC certificate number. Unique key for the institution table. A bank may have many quarterly reports. |
| `institution_name` | Institution name |
| `charter_class` | FDIC charter class in the institution snapshot. |
| `state` | State or territory code in the institution snapshot. |
| `established_date` | Date established |
| `active_flag` | FDIC active indicator at the institution snapshot. Historical quarters may predate this status. |
| `inactive_flag` | FDIC inactive indicator at the institution snapshot. Historical quarters may predate this status. |
| `last_updated_date` | Last FDIC update of the record |
| `failure_date` | FDIC closure date. The first FAILURE on or after the panel start is retained, or the latest earlier closure if none falls in the panel. Null if unmatched. |
| `estimated_dif_loss_k` | FDIC estimated loss to the insurance fund, thousands USD |
| `qbf_asset_k` | Assets at failure, thousands USD |
| `qbf_dep_k` | Deposits at failure, thousands USD |
| `assistance_date` | FDIC open-bank assistance date, selected using the same date rule as failure_date. Null if unmatched. |
| `failed_ever` | True if a closure date was matched for this certificate in the failures feed. Outcome information. |
| `assisted_ever` | True if an open-bank assistance date was matched for this certificate. Outcome information. |

## Version history

- **Version 2.** `tier1_rbc_ratio`, `cet1_ratio` and `total_rbc_ratio` are now NaN for CBLR-electing banks (47,348 rows). Version 1 stored 0.0 there, which a post-publication audit identified as a non-reporting placeholder. No other column and no row, label or key changed.
- Version 1: first release.

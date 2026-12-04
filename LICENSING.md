# Licensing

This repository does not carry a single licence. Each publication has its own licence terms, set out in the publication's folder and on its Kaggle page. Check the terms of each item before reusing it.

## How to find the licence for an item

1. Open the publication's folder under `datasets/`, `notebooks/` or `research/`.
2. Read the `LICENSE` file, if there is one, and the licence and attribution sections of its `README.md` and `DATA_CARD.md`.
3. Compare with the licence shown on the matching Kaggle page.

Data, code, prose and figures within one publication can be under different terms. No licence is assigned to anything in this repository by default, and no licence in one folder applies to another.

## Source data

Datasets here are derived from data published by others. Source licences and attribution requirements continue to apply to the derived files wherever they appear. Where a source requires credit, redistributions must keep that credit. Neither source publisher endorses these compilations unless a publication says so.

Redistribution rights are checked before any dataset is built, and the result is recorded in the publication's Data Card.

## Published items

| Publication | Data | Original code | Source attribution |
|---|---|---|---|
| [Global Electricity and Economic Development](datasets/global-electricity-economic-development/) | CC BY 4.0 | MIT (Python in `build_dataset.py` and notebook code cells) | Ember and the World Bank, as credited in the publication's `LICENSE` and `DATA_CARD.md` |
| [Great Britain Road Accidents (2021 to 2025)](datasets/great-britain-road-accidents-2021-2025/) | Open Government Licence v3.0 | No licence declared; rights reserved by the owner | UK Department for Transport, STATS19 road safety open data. Contains public sector information licensed under the Open Government Licence v3.0. Crown copyright. |
| [US Bank Failures & Call Reports 2001-2026](datasets/us-bank-failures-call-reports-2001-2026/) | Source data: US Public Domain, as stated in the FDIC's records on Data.gov (see below). The panel structure, cleaning and labels may be used, shared and adapted for any purpose, including commercially, with credit to the dataset and the FDIC. | No licence declared; rights reserved by the owner | Federal Deposit Insurance Corporation (FDIC), BankFind Suite API (Institutions, Financials and Failures). The FDIC does not endorse this derived panel. |
| [30 Years of Baby Names: England & Wales](datasets/baby-names-england-wales/) | Open Government Licence v3.0 | No licence declared; rights reserved by the owner | Office for National Statistics, *Baby names in England and Wales: 1996 to 2025*. Source: Office for National Statistics licensed under the Open Government Licence v3.0. Crown copyright 2026. ONS does not endorse this reshaped version. |

For the electricity publication the owner reserves rights in the original prose and figures. Source data and other third-party material keep their existing licences. For the Great Britain publication, the licence for the data is stated in its Data Card and on its Kaggle page. Its build script and notebook have no separate licence.

For the FDIC publication, the FDIC publishes its BankFind data in the Data.gov catalogue under the US Public Domain label (`https://www.usa.gov/publicdomain/label/1.0/`). Each of the four records below states that the distribution "may be copied, published, distributed, transmitted, cited, and adapted consistent with the stated license", lists the use restriction as "Unrestricted" and names the FDIC as publisher and rights holder:

- [Bank Failures and Assistance Data](https://catalog.data.gov/dataset/bank-failures-and-assistance-data) (lists `https://api.fdic.gov/banks/failures`)
- [Institution Financial and Regulatory Data](https://catalog.data.gov/dataset/institution-financial-and-regulatory-data)
- [FDIC Banking Demographic and Headquarter Locations](https://catalog.data.gov/dataset/fdic-banking-demographic-and-headquarter-locations) (lists `https://api.fdic.gov/banks/institutions/`)
- [FDIC Institutions Name and Location](https://catalog.data.gov/dataset/fdic-institutions-name-and-location)

The records were read on 4 December 2026. The pipeline's `failures` and `institutions` endpoints are the ones those records list. The `financials` endpoint is not listed by URL: the financial record's only distribution is the BankFind Financial Reports page. Every field the pipeline requests from that endpoint is defined in the FDIC's official API dictionary for it, and 25 of the 26 appear under the same codes in the FDIC's All Financial Reports workbook, which documents the variables behind those reports. That links the endpoint's variables to the record's dataset; that the record's Public Domain terms extend to the API delivery is still an inference, stated as such on the project page. Kaggle lists the licence as "Other". The derived panel terms above are the owner's statement. The pipeline code and notebooks have no separate licence.

For the baby names publication, the data licence is stated in its Data Card and on its Kaggle page, where the licence field reads "Other" and the Open Government Licence v3.0 terms are in the description. Its build script and notebook have no separate licence. The CSV (about 12 MB) is stored in the project folder.

The Great Britain CSV and the two FDIC tables are not stored in the repository because of their size. They are versioned GitHub Release assets, with their SHA-256 hashes on each project page, and they are also on Kaggle under the terms above.

Items added later will be listed here with their own terms.

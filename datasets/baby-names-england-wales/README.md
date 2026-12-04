# 30 Years of Baby Names: England & Wales

First names given to live births in England and Wales from 1996 to 2025, reshaped from the Office for National Statistics (ONS) workbook into one tidy table with a row for each name, sex and year.

- Kaggle dataset: [30 Years of Baby Names: England & Wales](https://www.kaggle.com/datasets/zehrakamaci/baby-names-england-wales) (version 1)
- Kaggle notebook: [Baby Names England and Wales 1996-2025 Starter](https://www.kaggle.com/code/zehrakamaci/baby-names-england-and-wales-1996-2025-starter) (version 1)

![Six names, 1996 to 2025](figures/six_names_1996_2025.png)

## Overview

| | |
|---|---|
| Rows | 363,706 (200,931 girls, 162,775 boys) |
| Columns | 7: `name`, `sex`, `year`, `count`, `rank`, `name_length`, `decade` |
| Distinct spellings | 39,478 |
| Period | Births in 1996 to 2025 |
| Geography | England and Wales. Scotland and Northern Ireland publish separately. |
| Key | `name` + `sex` + `year` (unique) |
| Size | 11,667,500 bytes, UTF-8 CSV |
| Updates | None planned. This is a fixed historical release. |

## Source

ONS, [*Baby names in England and Wales: 1996 to 2025*](https://www.ons.gov.uk/peoplepopulationandcommunity/birthsdeathsandmarriages/livebirths/datasets/babynamesinenglandandwalesfrom1996), workbook `babynames1996to2025.xlsx`, released 9 July 2026 and retrieved on 4 December 2026. The workbook cover sheet says "Released: 09 July 2025", which looks like a typo. The Data Card explains why.

## What to know before using it

- A name missing from a year has no published count. ONS redacts counts of 2 or fewer and marks unavailable cells `[x]`. The workbook does not say whether a name had no recorded births or fewer than 3, so treat the count as unknown, not zero.
- Counts do not add up to total births, because small counts are withheld.
- Spellings are exact. Mohammed, Muhammad and Mohammad are separate names.
- Ranks are the ONS ranks. Tied counts share a rank, so they cannot be recalculated from the visible rows.
- The 1990s cover 1996 to 1999 and the 2020s cover 2020 to 2025.
- Read the CSV with `keep_default_na=False` in pandas, or the name "Nan" (7 rows) is read as missing.

## Files

| File | Contents |
|---|---|
| [`baby_names_1996_2025.csv`](baby_names_1996_2025.csv) | The dataset |
| [`DATA_CARD.md`](DATA_CARD.md) | Source, licence, columns, method, validation and limitations |
| [`build_dataset.py`](build_dataset.py) | Checks the ONS workbook, builds the CSV and runs 14 validation checks |
| [`starter_notebook.ipynb`](starter_notebook.ipynb) | Starter notebook with three charts |
| [`dataset-metadata.json`](dataset-metadata.json) | The metadata file used to create the Kaggle dataset |
| [`requirements.txt`](requirements.txt) | Python packages for the notebook and build script |

## SHA-256 hashes

These match the files published on Kaggle.

```
c453a246d2816f155d05bdb95725a85b4dcbf7a7ad78f7a0f287dd52c2bae940  baby_names_1996_2025.csv
3ff8adf26e137c1721c0dfbd47cda07eeabf39eef3aad56445edd11ba77e1c32  build_dataset.py
6c259475ed4a53a30abc82a609685ae4921d0954710e49c430a666e0ea8c7b18  DATA_CARD.md
5192a8d68bea1b13f44de3a15cb9181ef1e39c5f72e695d8f9f66f2d61e83cd7  starter_notebook.ipynb
0236956ad8a12c9a13d6be9f8d74e8cbcb9ed5c864de4db694bb55921948804b  dataset-metadata.json
```

The source workbook has the hash `bf7b10486ab20d0b32e4bc87385112f4555210f61e34eaac3574a0d8a658c0d4`.

## Use it

The CSV is in this folder, and no account is needed.

```python
import pandas as pd

df = pd.read_csv("baby_names_1996_2025.csv", keep_default_na=False, na_values=[""])
print(df[(df.year == 2025) & (df["rank"] <= 5)])
```

Run the notebook from this folder:

```sh
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
jupyter lab starter_notebook.ipynb
```

To rebuild from the ONS workbook, run `python build_dataset.py --out-dir rebuild`. The script downloads the workbook, stops if its hash differs from the audited edition, and writes nothing in that case. The stored notebook outputs come from a local run. The notebook also ran without errors on Kaggle against the published dataset.

## Kaggle metadata

The Kaggle page has an expected update frequency of Never, a cover image, a description for every file and every column, the source and collection methodology, and the tags europe, demographics, beginner and data visualization. Its usability score is 10.00. Kaggle did not accept the tag "united kingdom" in `dataset-metadata.json`, so "europe" replaced it. The Kaggle API did not apply the column descriptions, so they were entered in the Kaggle web editor with the wording and types in the metadata file. No data file was changed, and no new dataset version was created.

## Review status

An independent audit on 4 December 2026 compared every CSV row with the ONS workbook using a separate parser and found no data differences. It raised two material findings about public wording and four minor ones. These were corrected, and the corrected package was audited again until it passed, before publication.

## Licence and attribution

Source: Office for National Statistics licensed under the Open Government Licence v3.0. Crown copyright 2026. The data are reshaped from the original and are not endorsed by ONS. Terms: [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). No separate licence is declared for the build script or the notebook, so the owner reserves rights in them. See [LICENSING.md](../../LICENSING.md).

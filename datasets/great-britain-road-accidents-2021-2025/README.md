# Great Britain Road Accidents (2021 to 2025)

A collision-level dataset of police-reported personal-injury road collisions on public roads in Great Britain, built from the Department for Transport's STATS19 open data. Each row is one collision, with vehicle counts by type and casualty counts by severity.

- Kaggle dataset: [Great Britain Road Accidents (2021-2025)](https://www.kaggle.com/datasets/zehrakamaci/great-britain-road-accidents-2021-2025) (version 2)
- Kaggle notebook: [Great Britain Road Accidents 2021-2025 Starter](https://www.kaggle.com/code/zehrakamaci/great-britain-road-accidents-2021-2025-starter) (version 2)

## Overview

STATS19 publishes separate collision, vehicle and casualty tables. This dataset joins them into a single table with one row per collision, decodes the categorical codes using the official 2025 data guide and leaves genuine missing values blank. It is meant for exploring road safety patterns without first reconciling three source files.

| | |
|---|---|
| Rows | 513,801 collisions |
| Columns | 35 |
| Period | 1 January 2021 to 31 December 2025 (final validated annual data only) |
| Geography | Great Britain (England, Scotland and Wales). Northern Ireland is not part of STATS19. |
| Size | 129,895,962 bytes (about 124 MB), UTF-8 CSV |
| Unit of observation | One collision, identified by `collision_index` |

## Data sources

All data come from the UK Department for Transport, Road Safety Statistics, through the [Road safety open data](https://www.gov.uk/government/statistical-data-sets/road-safety-open-data) page on GOV.UK. The build uses the "last 5 years" collision, vehicle and casualty files and the 2025 data guide. The Data Card lists the exact source URLs, sizes, row counts and SHA-256 hashes.

## Method in brief

1. The vehicle table (937,265 rows) and casualty table (652,821 rows) are aggregated separately by `collision_index`, then joined to the collision table. They are never joined to each other directly.
2. Coded categories are decoded from the official data guide. Missing codes become empty cells, and nothing is imputed.
3. Duplicate calendar fields, OSGR coordinates, historic fields and person-level tables are left out to keep one compact row per collision.

`build_dataset.py` checks the size, hash and row count of every source file before building, and stops if any of them differ. The Data Card records the validation results. All checks passed with zero mismatches.

## What the published evidence shows

These figures come from the Data Card.

| Year | Collisions | Fatal | Serious | Slight | Injury-based reporting share |
|---|---:|---:|---:|---:|---:|
| 2021 | 101,087 | 1,474 | 21,284 | 78,329 | 49.62% |
| 2022 | 106,004 | 1,602 | 23,333 | 81,069 | 52.57% |
| 2023 | 104,258 | 1,522 | 23,438 | 79,298 | 53.73% |
| 2024 | 100,927 | 1,502 | 23,567 | 75,858 | 58.75% |
| 2025 | 101,525 | 1,453 | 25,191 | 74,881 | 86.53% |

The share of collisions recorded under injury-based reporting rises across the period, most sharply in 2025. The Data Card notes that injury-based systems tend to classify more non-fatal casualties as Serious, so the rise in Serious counts partly reflects how severity is recorded and should not be read as a change in road risk.

## Files

The CSV is about 124 MB, which is too large to commit here, so it is hosted on Kaggle only. Everything else is in this folder.

| File | Contents |
|---|---|
| `DATA_CARD.md` | Column definitions, validation results, source provenance and limitations |
| `build_dataset.py` | Downloads the sources, builds the table and runs the validation checks |
| `gb_road_accidents_2021_2025_starter.ipynb` | Starter notebook with saved outputs |
| `dataset-metadata.json` | The metadata submitted to Kaggle |
| Kaggle: `gb_road_accidents_2021_2025.csv` | The dataset itself |

## Downloading the data

Use the [Kaggle command line tool](https://github.com/Kaggle/kaggle-cli) with your own credentials:

```sh
pip install kaggle
kaggle datasets download zehrakamaci/great-britain-road-accidents-2021-2025 --unzip
```

Or from Python:

```python
import kagglehub

path = kagglehub.dataset_download("zehrakamaci/great-britain-road-accidents-2021-2025")
print(path)
```

Check the download against the published SHA-256 hash:

```sh
shasum -a 256 gb_road_accidents_2021_2025.csv
# 488f1f43c4d81c3dc01abe5485d06e4149e5f8aaccbb3b1b5b44ead69dc34e62
```

## Usage example

```python
import pandas as pd

df = pd.read_csv("gb_road_accidents_2021_2025.csv")
print(df.groupby("year")["collision_severity"].value_counts().unstack())
```

## Reproducing the build

Download the four source files named in the Data Card, then run the builder with the raw directory and an output path:

```sh
python3 build_dataset.py --raw-dir raw --output gb_road_accidents_2021_2025.csv
```

DfT updates its files in place, so an exact rebuild needs raw files that match the hashes in the Data Card. A later download can differ.

## Important limitations

- Only police-reported personal-injury collisions are included. Damage-only collisions and unreported injury collisions are not in STATS19.
- Collisions reported later by the public have more "unknown (self reported)" and missing values than police-attended collisions.
- The 2024 STATS19 update harmonised some fields and remapped older categories, so small boundary differences may remain in earlier years. `junction_detail = 0` does not guarantee that no junction was present.
- Severity recording changed between 2021 and 2025, so unadjusted comparisons of Serious and Slight counts across years or police forces are not strictly comparable.
- If you predict `collision_severity`, exclude `casualties_fatal`, `casualties_serious`, `casualties_slight`, `number_of_casualties`, `casualties_pedestrian` and `collision_injury_based`. They leak the outcome or reflect the recording system. The Data Card explains why.
- 217,897 `junction_control` values are blank and should not be assumed to mean "not applicable".

## Licence and attribution

The data are published under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Contains public sector information licensed under the Open Government Licence v3.0. Crown copyright, Department for Transport. Attribution is required when you share or reuse the data.

The Data Card and the Kaggle page state the licence for the data. No separate licence is declared for the build script or the notebook, so the owner reserves rights in them. See [LICENSING.md](../../LICENSING.md).

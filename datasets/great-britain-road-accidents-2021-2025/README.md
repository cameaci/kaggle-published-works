# Great Britain Road Accidents (2021 to 2025)

A collision-level table of police-reported personal-injury road collisions on public roads in Great Britain, built from the Department for Transport's STATS19 open data. Each row is one collision, with vehicle counts by type and casualty counts by severity. It is meant for exploring road safety patterns without first reconciling three separate source files.

Everything needed to read, run and check the work is available here. The data file is a GitHub Release download, and the notebook runs without a Kaggle account.

![Collisions by reported severity and year, and the share recorded through injury-based reporting](figures/severity_and_reporting_system.png)

## Overview

STATS19 publishes separate collision, vehicle and casualty tables. This dataset joins them into one table with one row per collision, decodes the categorical codes using the official 2025 data guide and leaves genuine missing values blank.

| | |
|---|---|
| Rows and columns | 513,801 collisions, 35 columns |
| Period | 1 January 2021 to 31 December 2025 (final validated annual data only) |
| Geography | Great Britain (England, Scotland and Wales). Northern Ireland is not part of STATS19. |
| Size | 129,895,962 bytes (about 124 MB), UTF-8 CSV |
| Key | `collision_index` (unique) |
| Data file | [GitHub Release download](https://github.com/cameaci/kaggle-published-works/releases/tag/gb-road-accidents-2021-2025-data-v2) |

## Questions the starter notebook asks

The notebook is a short set of starter checks rather than a study. It looks at the table's size and missing values, annual collision totals, severity counts and basic time patterns, and ends with notes on source, coverage and target leakage.

## Selected findings

These figures come from the Data Card and the notebook.

| Year | Collisions | Fatal | Serious | Slight | Injury-based reporting share |
|---|---:|---:|---:|---:|---:|
| 2021 | 101,087 | 1,474 | 21,284 | 78,329 | 49.62% |
| 2022 | 106,004 | 1,602 | 23,333 | 81,069 | 52.57% |
| 2023 | 104,258 | 1,522 | 23,438 | 79,298 | 53.73% |
| 2024 | 100,927 | 1,502 | 23,567 | 75,858 | 58.75% |
| 2025 | 101,525 | 1,453 | 25,191 | 74,881 | 86.53% |

Police forces moved from officer-assessed severity to injury-based reporting between 2021 and 2025. Injury-based systems tend to record more non-fatal injuries as Serious rather than Slight, so the rise in Serious counts partly reflects how severity is recorded. Unadjusted comparisons of Serious and Slight counts across years or police forces are not directly comparable.

![Police-reported road collisions in Great Britain, 2021 to 2025](figures/collisions_by_year.png)

![Collisions by hour of day, 2021 to 2025 combined](figures/collisions_by_hour.png)

## Method in brief

1. The vehicle table (937,265 rows) and casualty table (652,821 rows) are aggregated separately by `collision_index`, then joined to the collision table. They are never joined to each other directly.
2. Coded categories are decoded from the official data guide. Missing codes become empty cells, and nothing is imputed.
3. Duplicate calendar fields, OSGR coordinates, historic fields and person-level tables are left out to keep one compact row per collision.

`build_dataset.py` checks the size, hash and row count of each source file before building, and stops if any differ. The [Data Card](DATA_CARD.md) records the validation results. All checks passed with zero mismatches.

## Files

| File | Contents |
|---|---|
| [`DATA_CARD.md`](DATA_CARD.md) | Column definitions, validation results, source provenance and limitations |
| [`gb_road_accidents_2021_2025_starter.ipynb`](gb_road_accidents_2021_2025_starter.ipynb) | Starter notebook with saved outputs, readable directly on GitHub |
| [`build_dataset.py`](build_dataset.py) | Downloads the sources, builds the table and runs the validation checks |
| [`figures/`](figures/) | Charts extracted unchanged from the notebook's saved outputs |
| [`requirements.txt`](requirements.txt) | Python packages needed to run the notebook |
| [`dataset-metadata.json`](dataset-metadata.json) | The metadata submitted to Kaggle |
| Release asset: `gb_road_accidents_2021_2025.csv` | The dataset |

## Get the data and run the notebook

No credentials are needed. The CSV is too large to commit, so it is attached to a GitHub Release.

```sh
git clone https://github.com/cameaci/kaggle-published-works.git
cd kaggle-published-works/datasets/great-britain-road-accidents-2021-2025
curl -L -O https://github.com/cameaci/kaggle-published-works/releases/download/gb-road-accidents-2021-2025-data-v2/gb_road_accidents_2021_2025.csv
shasum -a 256 gb_road_accidents_2021_2025.csv
# 488f1f43c4d81c3dc01abe5485d06e4149e5f8aaccbb3b1b5b44ead69dc34e62

python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
jupyter lab gb_road_accidents_2021_2025_starter.ipynb
```

Keep the CSV in this folder and run the notebook from here. The downloaded CSV is ignored by Git. The hash above was checked against the release file on 4 December 2026 and matches the Kaggle file.

Checked on 4 December 2026: the notebook ran from a clean copy with no errors. The printed output and tables of every code cell matched the saved outputs, apart from the line that reports where the file was loaded from, and it produced the same three figures.

A minimal example:

```python
import pandas as pd

df = pd.read_csv("gb_road_accidents_2021_2025.csv", low_memory=False)
print(df.groupby("year")["collision_severity"].value_counts().unstack())
```

To rebuild from the Department for Transport files instead, download the four source files named in the Data Card, then run:

```sh
python3 build_dataset.py --raw-dir raw --output gb_road_accidents_2021_2025.csv
```

DfT updates its files in place, so an exact rebuild needs raw files that match the hashes in the Data Card.

## Important limitations

- Only police-reported personal-injury collisions are included. Damage-only collisions and unreported injury collisions are not in STATS19.
- Collisions reported later by the public have more "unknown (self reported)" and missing values than police-attended collisions.
- The 2024 STATS19 update harmonised some fields and remapped older categories, so small boundary differences may remain in earlier years. `junction_detail = 0` does not guarantee that no junction was present.
- Severity recording changed during the period, as described above.
- If you predict `collision_severity`, exclude `casualties_fatal`, `casualties_serious`, `casualties_slight`, `number_of_casualties`, `casualties_pedestrian` and `collision_injury_based`. They leak the outcome or reflect the recording system.
- 217,897 `junction_control` values are blank and should not be assumed to mean "not applicable".

## Review status

The release received a final independent review with a pass verdict after corrections were made.

## Licence and attribution

The data are published under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Contains public sector information licensed under the Open Government Licence v3.0. Crown copyright, Department for Transport. Attribution is required when you share or reuse the data. Source: [Road safety open data on GOV.UK](https://www.gov.uk/government/statistical-data-sets/road-safety-open-data).

No separate licence is declared for the build script or the notebook, so the owner reserves rights in them. See [LICENSING.md](../../LICENSING.md).

## Optional Kaggle publication

The same dataset and notebook are also on Kaggle: [dataset](https://www.kaggle.com/datasets/zehrakamaci/great-britain-road-accidents-2021-2025) · [notebook](https://www.kaggle.com/code/zehrakamaci/great-britain-road-accidents-2021-2025-starter).

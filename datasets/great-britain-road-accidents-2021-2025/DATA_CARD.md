# Great Britain Road Accidents (2021 to 2025)

## Overview

`gb_road_accidents_2021_2025.csv` is a collision-level dataset of police-reported personal-injury road collisions on public roads in Great Britain from 2021 to 2025. It uses the final validated Department for Transport (DfT) STATS19 records for those five calendar years.

Each row represents one collision (`513,801` rows in total). The table includes separate vehicle counts by type (`937,265` vehicles) and casualty counts by severity and pedestrian involvement (`652,821` casualties). Categorical codes are decoded using the official 2025 DfT STATS19 data guide, and genuine missing values are left blank rather than imputed.

## Source Attribution and Licensing

- Publisher: UK Department for Transport (DfT), Road Safety Statistics
- Official source page: [Road safety open data (GOV.UK)](https://www.gov.uk/government/statistical-data-sets/road-safety-open-data) (page last updated 26 November 2026)
- Source files used ("Latest 5 years of data" and 2025 Data Guide):
  - `dft-road-casualty-statistics-collision-last-5-years.csv`
  - `dft-road-casualty-statistics-vehicle-last-5-years.csv`
  - `dft-road-casualty-statistics-casualty-last-5-years.csv`
  - `dft-road-casualty-statistics-road-safety-open-dataset-data-guide-2025.xlsx` (`2024_code_list` sheet)
- Licence: [Open Government Licence v3.0 (OGL v3.0)](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) (Crown copyright, Department for Transport). Attribution is required when sharing or reusing this data.

## Coverage and Dimensions

- Geographic scope: Great Britain (England, Scotland and Wales). Northern Ireland is not part of STATS19.
- Temporal coverage: `2021-01-01` to `2025-12-31` (final validated annual data only; provisional 2026 figures are excluded).
- Dimensions: `513,801` rows by `35` columns (`123.88 MB` / `129,895,962` bytes, UTF-8 CSV).
- Collisions by year:
  - 2021: `101,087`
  - 2022: `106,004`
  - 2023: `104,258`
  - 2024: `100,927`
  - 2025: `101,525`

## Processing Summary

The dataset is built reproducibly by [`build_dataset.py`](build_dataset.py):

1. Separate pre-aggregation: The raw Vehicles table (`937,265` rows) and Casualties table (`652,821` rows) are aggregated separately by `collision_index` before joining. They are never joined directly to each other, which avoids duplicate rows.
2. One-to-one collision join: The vehicle and casualty counts are left-joined onto the Collisions table (`513,801` rows) using `collision_index`.
3. Decoding and calendar fields: Coded categories are decoded from the `2024_code_list` sheet in the 2025 data guide. ISO `date` (`YYYY-MM-DD`), `year`, `month`, `weekday` and `hour` are taken from `date` and `time`. For `8,498` collisions where `junction_detail_historic` is `99` and harmonised `junction_detail` is `-1`, `junction_detail` is restored to code `99` (`"unknown (self reported)"`) to match the official `2011_to_2024_conversion` sheet. No other missing values are filled in.
4. No imputation: Missing tokens (`-1`, `NULL`, empty strings, and out-of-range or unknown speed limits `-1` and `99`) become empty CSV cells (`""`). Explicit guide labels such as `"Unknown"`, `"unknown (self reported)"`, `"Darkness - lighting unknown"` and `"Unallocated"` are kept as they appear in the source. All `217,897` blank `junction_control` entries are kept blank rather than assuming they are all "not applicable".
5. Column selection: Duplicate calendar and reference columns, OSGR easting and northing coordinates, historic fields such as `junction_detail_historic`, and person-level driver and casualty tables are omitted to keep one compact row per collision.

## Column Definitions

| Column | Type | Description |
|---|---|---|
| `collision_index` | string | Unique collision identifier combining year and police force reference number. |
| `date` | date | Collision date in YYYY-MM-DD format, converted from DD/MM/YYYY. |
| `time` | string | Reported collision time on the 24-hour clock (HH:MM). |
| `year` | integer | Calendar year (2021 to 2025), matching collision_year. |
| `month` | integer | Calendar month (1 to 12). |
| `weekday` | string | Day name (Monday to Sunday), matching decoded day_of_week. |
| `hour` | integer | Hour of the day (0 to 23) parsed from time. |
| `latitude` | number | WGS84 latitude; blank if missing (53 missing, 0.010%). |
| `longitude` | number | WGS84 longitude; blank if missing (53 missing, 0.010%). |
| `local_authority_ons_district` | string | ONS code for the local authority district (for example, E06000001). |
| `collision_severity` | string | Decoded severity (Fatal, Serious or Slight), based on the most severely injured casualty. |
| `collision_injury_based` | string | Reporting system used (Based on Injury code reporting or Based on severity reporting). |
| `speed_limit` | integer | Posted speed limit in mph (20, 30, 40, 50, 60 or 70); -1 and 99 set to blank (3 missing, 0.001%). |
| `road_type` | string | Decoded road layout (Single carriageway, Dual carriageway, Roundabout, One way street, Slip road, One way street/Slip road or Unknown). |
| `junction_detail` | string | Decoded junction type under the 2024 STATS19 rules (11,484 blank, 2.235%; 9,927 unknown (self reported), including 8,498 restored from historic code 99). Legacy roundabouts and slip roads map to Not at junction or within 20 metres. |
| `junction_control` | string | Decoded junction traffic control (217,897 blank, 42.409%, kept blank without assuming not applicable; 11,210 unknown (self reported)). |
| `weather_conditions` | string | Decoded weather conditions (12 missing, 0.002%; 14,566 Unknown). |
| `light_conditions` | string | Decoded lighting conditions (34 missing, 0.007%; 8,596 Darkness - lighting unknown). |
| `road_surface_conditions` | string | Decoded road surface state (3,527 missing, 0.686%; 6,721 unknown (self reported)). |
| `urban_or_rural_area` | string | Decoded ONS urban or rural area class (8 missing, 0.002%; 50 Unallocated). |
| `number_of_vehicles` | integer | Total vehicles involved as recorded in the Collisions table. |
| `number_of_casualties` | integer | Total casualties injured as recorded in the Collisions table. |
| `vehicles_car` | integer | Count of cars (vehicle_type 9) involved in the collision. |
| `vehicles_taxi` | integer | Count of taxis or private hire cars (vehicle_type 8) involved in the collision. |
| `vehicles_motorcycle` | integer | Count of motorcycles across all engine sizes, electric motorcycles and unknown cc (vehicle_type 2, 3, 4, 5, 23, 97). |
| `vehicles_pedal_cycle` | integer | Count of pedal cycles (vehicle_type 1) involved in the collision. |
| `vehicles_van_lgv` | integer | Count of vans and light goods vehicles up to 3.5 tonnes (vehicle_type 19). |
| `vehicles_hgv` | integer | Count of confirmed heavy goods vehicles over 3.5 tonnes (vehicle_type 20 and 21 only: 17,293 total across 2021 to 2025; 3,517 in 2025). Code 98 (unknown weight) is placed in vehicles_other. |
| `vehicles_bus_coach` | integer | Count of minibuses with 8 to 16 seats and buses or coaches with 17 or more seats (vehicle_type 10 and 11). |
| `vehicles_other` | integer | Count of ridden horses, agricultural vehicles, trams, mobility scooters, personal powered transporters, other vehicles and goods vehicles of unknown weight (codes 16, 17, 18, 22, 33, 90, 98; includes 3,920 code 98 vehicles across 3,867 collisions). |
| `vehicles_unknown_type` | integer | Count of vehicles coded 99 (unknown, self-reported), -1 or missing in vehicle_type. |
| `casualties_fatal` | integer | Count of fatally injured casualties (casualty_severity 1). Post-event outcome variable; exclude when predicting collision_severity. |
| `casualties_serious` | integer | Count of seriously injured casualties (casualty_severity 2). Post-event outcome variable; exclude when predicting collision_severity. |
| `casualties_slight` | integer | Count of slightly injured casualties (casualty_severity 3). Post-event outcome variable; exclude when predicting collision_severity. |
| `casualties_pedestrian` | integer | Count of pedestrian casualties (casualty_class 3). Post-event outcome variable; exclude when predicting collision_severity. |

## Validation Results

All checks run when generating the CSV passed with zero mismatches:

- Primary key uniqueness: `513,801` unique `collision_index` values (`0` duplicates).
- Merge cardinality: exact 1:1 match (`513,801` output rows = `513,801` collision rows).
- Unmatched records: `0` collisions without vehicles, `0` vehicles without collisions, `0` collisions without casualties, and `0` casualties without collisions.
- Vehicle count check: `number_of_vehicles == raw vehicle row count == sum(9 vehicle category columns)` across all `513,801` collisions (`0` mismatches).
- Casualty count check: `number_of_casualties == raw casualty row count == casualties_fatal + casualties_serious + casualties_slight` across all `513,801` collisions (`0` mismatches).
- Internal consistency: `0` mismatches between derived `year` and `collision_year`, `0` mismatches between derived `weekday` and decoded `day_of_week`, and `0` mismatches between `collision_severity` and the most severe casualty (`Fatal` if `casualties_fatal > 0`, else `Serious` if `casualties_serious > 0`, else `Slight`).

## Junction Comparability and Missingness in `junction_control`

1. `junction_detail = 0` does not guarantee that no junction was present. Under DfT's official `2011_to_2024_conversion` mapping from the older STATS19 specification to the 2024 harmonised schema, `27,734` roundabouts (`junction_detail_historic = 1`), `5,560` mini-roundabouts (`2`) and `4,431` slip roads (`5`), or `37,725` collisions in total, are mapped to `"Not at junction or within 20 metres"`. When comparing junction and non-junction collisions, check `road_type` as well because `road_type` still keeps `Roundabout` and `Slip road`.
2. Raw source discrepancy in unknown junction codes: in the raw Collisions file, `8,498` collisions had `junction_detail_historic = 99` (`Unknown (self rep only)`) alongside harmonised `junction_detail = -1` (`Data missing or out of range`). Because the official conversion sheet maps historic `99` to harmonised `99`, `build_dataset.py` restores those `8,498` records to code `99` (`"unknown (self reported)"`) without inferring any other missing values. This leaves `11,484` blank (`2.235%`) and `9,927` `"unknown (self reported)"` (`1.932%`) rows.
3. Blank `junction_control` entries (`217,897` rows, `42.409%`, coded `-1` in raw data) are kept blank. They should not be assumed to mean "not applicable": `213,958` occur where `junction_detail` is `"Not at junction or within 20 metres"` (which includes converted roundabouts and slip roads), `3,449` occur at coded junctions (`1,397` T or staggered, `1,053` Other junction, `666` Using private drive or entrance, `259` Crossroads, `74` Junction with more than four arms), `436` occur with blank `junction_detail`, and `54` occur with `"unknown (self reported)"` `junction_detail`.

## Input Provenance and Reproducibility

`build_dataset.py` checks the exact byte size, SHA-256 hash and row count of all four source files before building the CSV, and stops without writing output if any file differs.

| Input Role | Filename | Official Source URL | Retrieved (UTC) | Size (Bytes) | Expected Rows | SHA-256 |
|---|---|---|---|---:|---:|---|
| Collisions | `dft-road-casualty-statistics-collision-last-5-years.csv` | `https://data.dft.gov.uk/road-accidents-safety-data/dft-road-casualty-statistics-collision-last-5-years.csv` | `2026-12-04T12:30:07Z` | `97,669,586` | `513,801` | `06a03c0e5504175e23ed98e3e0b4767ac61d396c073405a1bddab9339c18f948` |
| Vehicles | `dft-road-casualty-statistics-vehicle-last-5-years.csv` | `https://data.dft.gov.uk/road-accidents-safety-data/dft-road-casualty-statistics-vehicle-last-5-years.csv` | `2026-12-04T12:30:18Z` | `103,660,310` | `937,265` | `b0083814281551edc26f25ea78c27b6264ebca9acd3167685b539fa94dcf93ab` |
| Casualties | `dft-road-casualty-statistics-casualty-last-5-years.csv` | `https://data.dft.gov.uk/road-accidents-safety-data/dft-road-casualty-statistics-casualty-last-5-years.csv` | `2026-12-04T12:30:25Z` | `53,685,509` | `652,821` | `870be5a934ae10baf5c52163d59eccba0ab2f40327ffa6b2bd354d2e7ee6b108` |
| Data Guide | `dft-road-casualty-statistics-road-safety-open-dataset-data-guide-2025.xlsx` | `https://assets.publishing.service.gov.uk/media/6ab2a71d997a4b2950cced58/dft-road-casualty-statistics-road-safety-open-dataset-data-guide-2025.xlsx` | `2026-12-04T12:30:25Z` | `85,112` | N/A | `51b08606ef3dad1ae5d4c8726241b022fc8e4bbdc910ef0e5cc2fb92b054fc12` |

Exact reproduction command:

```sh
python3 projects/gb_road_accidents_2021_2025/build_dataset.py \
  --raw-dir ~/KaggleData/gb_road_accidents_2021_2025/raw \
  --output projects/gb_road_accidents_2021_2025/gb_road_accidents_2021_2025.csv
```

Snapshot provenance limitation: GOV.UK and `data.dft.gov.uk` do not provide dated, immutable snapshot URLs for the three STATS19 CSV files. Both the `last-5-years` endpoints and the per-year `2021` to `2025` endpoints are updated in place when DfT publishes new annual releases or revisions (such as the November 2026 `age_of_vehicle` fix to 2025 data). Only the 2025 Data Guide is served from a content-addressed GOV.UK media path (`Last-Modified: Tue, 22 Sep 2026 16:04:45 GMT`). Exact reproduction of this release therefore depends on keeping the raw files matching the SHA-256 hashes above.

## Severity-Reporting Changes (Trend and Cross-Force Comparisons)

Between 2021 and 2025, UK police forces moved from officer-assessed severity reporting to injury-based reporting systems (such as CRASH and COPA), where officers record specific injuries and severity is assigned automatically. As DfT documents, injury-based systems tend to classify more non-fatal casualties as Serious rather than Slight.

The share of collisions recorded through injury-based reporting (`collision_injury_based == "Based on Injury code reporting"`) rises across the period, especially between 2024 and 2025:

| Year | Total Collisions | Fatal | Serious | Slight | Injury-Based Reporting | Severity-Based Reporting | Injury-Based Share |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2021 | 101,087 | 1,474 | 21,284 | 78,329 | 50,158 | 50,929 | 49.62% |
| 2022 | 106,004 | 1,602 | 23,333 | 81,069 | 55,729 | 50,275 | 52.57% |
| 2023 | 104,258 | 1,522 | 23,438 | 79,298 | 56,017 | 48,241 | 53.73% |
| 2024 | 100,927 | 1,502 | 23,567 | 75,858 | 59,297 | 41,630 | 58.75% |
| 2025 | 101,525 | 1,453 | 25,191 | 74,881 | 87,848 | 13,677 | 86.53% |

Implication: higher `Serious` counts (from `21,284` in 2021 to `25,191` in 2025) and lower `Slight` counts partly reflect this change in recording systems rather than changes in underlying road risk. Unadjusted comparisons of `Serious` and `Slight` counts across years or police forces are therefore not strictly comparable. For severity-adjusted trends, refer to DfT's [Severity Adjustment Guide](https://www.gov.uk/government/publications/guide-to-severity-adjustments-for-reported-road-casualty-statistics) and the continuous adjustment probability columns (`collision_adjusted_severity_serious` and `collision_adjusted_severity_slight`) in the raw source files.

## Target Leakage Warning (Severity Prediction)

If you use this dataset to predict `collision_severity` (or fatal/serious severity), exclude all outcome-derived casualty columns from the features:

- `casualties_fatal`, `casualties_serious`, `casualties_slight`: direct leakage. Because `collision_severity` equals the most severe casualty in each collision (`0` mismatches in validation), these three columns determine the target completely.
- `number_of_casualties` and `casualties_pedestrian`: post-event outcome leakage. Both are known only after the collision happens and are closely tied to severity.
- `collision_injury_based`: reporting-system indicator. It records which system the police force used, which directly affects whether an injury is classed as Serious or Slight rather than reflecting pre-collision risk.
- `vehicles_unknown_type` and `"unknown (self reported)"` values: can act as indirect proxies for severity, because police usually attend fatal and serious collisions whereas minor collisions are more often self-reported.

## Key Limitations

1. Police-reported personal-injury collisions only: damage-only collisions and unreported injury collisions are not in STATS19.
2. Self-reporting differences: collisions reported later by the public (online or at a police station) have higher shares of `"unknown (self reported)"` and missing road or weather fields than police-attended collisions.
3. 2024 schema harmonisation: the 2024 STATS19 update unified fields such as `junction_detail` and remapped older categories, so small classification boundary differences may remain in earlier years.
4. Source revisions: DfT noted in November 2026 that earlier 2025 `age_of_vehicle` omissions were corrected where possible in the raw Vehicle file; vehicle age is not included in this collision-level table.

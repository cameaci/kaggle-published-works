#!/usr/bin/env python3
"""Build an analysis-ready Great Britain STATS19 collision dataset (2021-2025).

Downloads (if absent) the official Department for Transport STATS19 "Latest 5 years
of data" Collisions, Vehicles, and Casualties CSV files alongside the 2025 Open
Dataset Data Guide, aggregates Vehicles and Casualties separately by
``collision_index``, decodes categorical fields without imputing missing values,
and emits a validated 1-row-per-collision CSV.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

RAW_FILES = {
    "collisions": {
        "filename": "dft-road-casualty-statistics-collision-last-5-years.csv",
        "url": (
            "https://data.dft.gov.uk/road-accidents-safety-data/"
            "dft-road-casualty-statistics-collision-last-5-years.csv"
        ),
        "sha256": "06a03c0e5504175e23ed98e3e0b4767ac61d396c073405a1bddab9339c18f948",
        "size_bytes": 97669586,
        "expected_rows": 513801,
        "retrieved_utc": "2026-12-04T12:30:07Z",
    },
    "vehicles": {
        "filename": "dft-road-casualty-statistics-vehicle-last-5-years.csv",
        "url": (
            "https://data.dft.gov.uk/road-accidents-safety-data/"
            "dft-road-casualty-statistics-vehicle-last-5-years.csv"
        ),
        "sha256": "b0083814281551edc26f25ea78c27b6264ebca9acd3167685b539fa94dcf93ab",
        "size_bytes": 103660310,
        "expected_rows": 937265,
        "retrieved_utc": "2026-12-04T12:30:18Z",
    },
    "casualties": {
        "filename": "dft-road-casualty-statistics-casualty-last-5-years.csv",
        "url": (
            "https://data.dft.gov.uk/road-accidents-safety-data/"
            "dft-road-casualty-statistics-casualty-last-5-years.csv"
        ),
        "sha256": "870be5a934ae10baf5c52163d59eccba0ab2f40327ffa6b2bd354d2e7ee6b108",
        "size_bytes": 53685509,
        "expected_rows": 652821,
        "retrieved_utc": "2026-12-04T12:30:25Z",
    },
    "data_guide": {
        "filename": "dft-road-casualty-statistics-road-safety-open-dataset-data-guide-2025.xlsx",
        "url": (
            "https://assets.publishing.service.gov.uk/media/"
            "6ab2a71d997a4b2950cced58/"
            "dft-road-casualty-statistics-road-safety-open-dataset-data-guide-2025.xlsx"
        ),
        "sha256": "51b08606ef3dad1ae5d4c8726241b022fc8e4bbdc910ef0e5cc2fb92b054fc12",
        "size_bytes": 85112,
        "expected_rows": None,
        "retrieved_utc": "2026-12-04T12:30:25Z",
    },
}

DEFAULT_RAW_DIR = (
    Path.home() / "KaggleData" / "gb_road_accidents_2021_2025" / "raw"
)
DEFAULT_OUTPUT = Path(__file__).resolve().parent / "gb_road_accidents_2021_2025.csv"

MISSING_TOKENS = {"", "NULL", "-1"}
VALID_SPEED_LIMITS = {"20", "30", "40", "50", "60", "70"}

# Mutually exclusive, collectively exhaustive vehicle_type groupings (2025 guide)
# Code 98 (Goods vehicle - unknown weight) is placed in vehicles_other, not vehicles_hgv.
VEHICLE_CATEGORIES = [
    ("vehicles_car", {"9"}),
    ("vehicles_taxi", {"8"}),
    ("vehicles_motorcycle", {"2", "3", "4", "5", "23", "97"}),
    ("vehicles_pedal_cycle", {"1"}),
    ("vehicles_van_lgv", {"19"}),
    ("vehicles_hgv", {"20", "21"}),
    ("vehicles_bus_coach", {"10", "11"}),
    ("vehicles_other", {"16", "17", "18", "22", "33", "90", "98"}),
    ("vehicles_unknown_type", {"99", "-1", "", "NULL"}),
]
VEHICLE_TYPE_TO_COL = {
    code: col for col, codes in VEHICLE_CATEGORIES for code in codes
}
VEHICLE_AGG_COLS = [col for col, _ in VEHICLE_CATEGORIES]

CASUALTY_AGG_COLS = [
    "casualties_fatal",
    "casualties_serious",
    "casualties_slight",
    "casualties_pedestrian",
]

DECODED_COLLISION_FIELDS = [
    "collision_severity",
    "collision_injury_based",
    "road_type",
    "junction_detail",
    "junction_control",
    "weather_conditions",
    "light_conditions",
    "road_surface_conditions",
    "urban_or_rural_area",
]

OUTPUT_COLUMNS = [
    "collision_index",
    "date",
    "time",
    "year",
    "month",
    "weekday",
    "hour",
    "latitude",
    "longitude",
    "local_authority_ons_district",
    "collision_severity",
    "collision_injury_based",
    "speed_limit",
    "road_type",
    "junction_detail",
    "junction_control",
    "weather_conditions",
    "light_conditions",
    "road_surface_conditions",
    "urban_or_rural_area",
    "number_of_vehicles",
    "number_of_casualties",
    *VEHICLE_AGG_COLS,
    *CASUALTY_AGG_COLS,
]


def ensure_raw_files(
    raw_dir: Path,
    download: bool = False,
    force_download: bool = False,
) -> dict[str, Path]:
    """Resolve raw input paths and optionally download missing/forced files."""
    if download or force_download:
        raw_dir.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}
    for key, meta in RAW_FILES.items():
        filename = str(meta["filename"])
        url = str(meta["url"])
        dest = raw_dir / filename
        if force_download or (download and (not dest.exists() or dest.stat().st_size == 0)):
            print(f"Downloading {filename}...")
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=120) as resp, dest.open("wb") as out:
                while chunk := resp.read(1024 * 1024):
                    out.write(chunk)
        paths[key] = dest
    return paths


def verify_raw_files(paths: dict[str, Path]) -> dict[str, tuple[str, int]]:
    """Verify existence, byte size, and SHA-256 digest of all pinned raw inputs."""
    verified: dict[str, tuple[str, int]] = {}
    for key, meta in RAW_FILES.items():
        path = paths[key]
        if not path.is_file():
            raise ValueError(f"Missing raw input file: {path}")
        size_bytes = path.stat().st_size
        expected_size = int(meta["size_bytes"])
        if size_bytes == 0 or size_bytes != expected_size:
            raise ValueError(
                f"Invalid size for {path.name}: expected {expected_size} bytes, got {size_bytes}"
            )
        hasher = hashlib.sha256()
        with path.open("rb") as fh:
            while chunk := fh.read(1024 * 1024):
                hasher.update(chunk)
        digest = hasher.hexdigest()
        expected_sha = str(meta["sha256"])
        if digest != expected_sha:
            raise ValueError(
                f"SHA-256 mismatch for {path.name}: expected {expected_sha}, got {digest}"
            )
        verified[key] = (digest, size_bytes)
    return verified


def _col_index_from_ref(cell_ref: str) -> int:
    """Convert an Excel cell reference (e.g. 'C12') to a 0-based column index."""
    idx = 0
    for ch in cell_ref:
        if ch.isalpha():
            idx = idx * 26 + (ord(ch.upper()) - ord("A") + 1)
        else:
            break
    return idx - 1


def load_code_list(guide_path: Path) -> dict[tuple[str, str], dict[str, str]]:
    """Parse the '2024_code_list' sheet from the official XLSX data guide."""
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    rel_attr = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"

    with zipfile.ZipFile(guide_path) as zf:
        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        target_rid = None
        for sheet in wb.findall(".//m:sheet", ns):
            if sheet.attrib.get("name") == "2024_code_list":
                target_rid = sheet.attrib[rel_attr]
                break
        if target_rid is None:
            raise ValueError("Sheet '2024_code_list' not found in data guide")

        rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        sheet_target = next(
            r.attrib["Target"] for r in rels if r.attrib["Id"] == target_rid
        )
        sheet_path = (
            sheet_target if sheet_target.startswith("xl/") else f"xl/{sheet_target.lstrip('/')}"
        )

        sst: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            sst_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in sst_root.findall("m:si", ns):
                sst.append("".join(t.text or "" for t in si.findall(".//m:t", ns)))

        sheet_root = ET.fromstring(zf.read(sheet_path))
        lookup: dict[tuple[str, str], dict[str, str]] = defaultdict(dict)

        for row in sheet_root.findall(".//m:sheetData/m:row", ns):
            vals = ["", "", "", "", ""]
            for cell in row.findall("m:c", ns):
                col_idx = _col_index_from_ref(cell.attrib.get("r", ""))
                if not 0 <= col_idx < 5:
                    continue
                cell_type = cell.attrib.get("t")
                v_el = cell.find("m:v", ns)
                if v_el is None:
                    is_el = cell.find("m:is", ns)
                    text = (
                        "".join(t.text or "" for t in is_el.findall(".//m:t", ns))
                        if is_el is not None
                        else ""
                    )
                elif cell_type == "s":
                    text = sst[int(v_el.text or "0")]
                else:
                    text = v_el.text or ""
                vals[col_idx] = text.strip()

            table, field, code, label, _ = vals
            if table and field and code and table != "table":
                lookup[(table, field)][code] = label

    return lookup


def aggregate_vehicles(
    vehicles_path: Path,
) -> tuple[dict[str, list[int]], int, int, int]:
    """Aggregate vehicle rows by collision_index without joining to casualties."""
    counts: dict[str, list[int]] = {}
    unexpected_types: Counter[str] = Counter()
    total_rows = 0
    code98_total = 0
    code98_cids: set[str] = set()
    n_cats = len(VEHICLE_AGG_COLS)
    cat_pos = {col: idx + 1 for idx, col in enumerate(VEHICLE_AGG_COLS)}

    with vehicles_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        idx_col = header.index("collision_index")
        type_col = header.index("vehicle_type")

        for row in reader:
            total_rows += 1
            cid = row[idx_col].strip()
            vtype = row[type_col].strip()
            if vtype == "98":
                code98_total += 1
                code98_cids.add(cid)
            mapped = VEHICLE_TYPE_TO_COL.get(vtype)
            if mapped is None:
                unexpected_types[vtype] += 1
                continue
            bucket = counts.get(cid)
            if bucket is None:
                bucket = [0] * (n_cats + 1)
                counts[cid] = bucket
            bucket[0] += 1
            bucket[cat_pos[mapped]] += 1

    if unexpected_types:
        raise ValueError(f"Unexpected vehicle_type codes encountered: {dict(unexpected_types)}")
    return counts, total_rows, code98_total, len(code98_cids)


def aggregate_casualties(
    casualties_path: Path,
) -> tuple[dict[str, list[int]], int]:
    """Aggregate casualty rows separately by collision_index."""
    counts: dict[str, list[int]] = {}
    unexpected_sev: Counter[str] = Counter()
    unexpected_cls: Counter[str] = Counter()
    total_rows = 0

    with casualties_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        idx_col = header.index("collision_index")
        sev_col = header.index("casualty_severity")
        cls_col = header.index("casualty_class")

        for row in reader:
            total_rows += 1
            cid = row[idx_col].strip()
            sev = row[sev_col].strip()
            cclass = row[cls_col].strip()
            if sev not in {"1", "2", "3"}:
                unexpected_sev[sev] += 1
            if cclass not in {"1", "2", "3"}:
                unexpected_cls[cclass] += 1

            bucket = counts.get(cid)
            if bucket is None:
                # [total_cas, fatal, serious, slight, pedestrian]
                bucket = [0, 0, 0, 0, 0]
                counts[cid] = bucket
            bucket[0] += 1
            if sev == "1":
                bucket[1] += 1
            elif sev == "2":
                bucket[2] += 1
            elif sev == "3":
                bucket[3] += 1
            if cclass == "3":
                bucket[4] += 1

    if unexpected_sev or unexpected_cls:
        raise ValueError(
            f"Unexpected casualty codes: severity={dict(unexpected_sev)}, "
            f"class={dict(unexpected_cls)}"
        )
    return counts, total_rows


def _decode(
    lookup: dict[tuple[str, str], dict[str, str]],
    field: str,
    raw_val: str,
    unmapped: Counter[tuple[str, str]],
) -> str:
    val = raw_val.strip()
    if val in MISSING_TOKENS:
        return ""
    label = lookup[("collision", field)].get(val)
    if label is None:
        unmapped[(field, val)] += 1
        return ""
    return label


def build_dataset(
    raw_dir: Path,
    output_path: Path,
    download: bool = False,
    force_download: bool = False,
) -> None:
    """Execute the full STATS19 ETL pipeline and print validation metrics."""
    paths = ensure_raw_files(raw_dir, download=download, force_download=force_download)
    verified_inputs = verify_raw_files(paths)
    lookup = load_code_list(paths["data_guide"])

    print("Aggregating Vehicles by collision_index...")
    veh_agg, raw_veh_rows, code98_total, code98_collisions = aggregate_vehicles(
        paths["vehicles"]
    )
    if raw_veh_rows != RAW_FILES["vehicles"]["expected_rows"]:
        raise ValueError(
            f"Unexpected vehicles row count: expected {RAW_FILES['vehicles']['expected_rows']}, got {raw_veh_rows}"
        )

    print("Aggregating Casualties by collision_index...")
    cas_agg, raw_cas_rows = aggregate_casualties(paths["casualties"])
    if raw_cas_rows != RAW_FILES["casualties"]["expected_rows"]:
        raise ValueError(
            f"Unexpected casualties row count: expected {RAW_FILES['casualties']['expected_rows']}, got {raw_cas_rows}"
        )

    print("Processing Collisions and writing analysis-ready CSV...")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    seen_cids: set[str] = set()
    duplicate_cids = 0
    raw_col_rows = 0
    unmatched_col_no_veh = 0
    unmatched_col_no_cas = 0
    veh_count_mismatch = 0
    veh_sum_mismatch = 0
    cas_count_mismatch = 0
    cas_sum_mismatch = 0
    year_mismatch = 0
    weekday_mismatch = 0
    severity_consistency_mismatch = 0
    junc_restored_99 = 0
    total_hgv = 0
    hgv_2025 = 0
    hgv_pos = VEHICLE_AGG_COLS.index("vehicles_hgv")

    unmapped_codes: Counter[tuple[str, str]] = Counter()
    speed_out_of_range: Counter[str] = Counter()
    year_counts: Counter[str] = Counter()
    year_severity: dict[str, Counter[str]] = defaultdict(Counter)
    year_injury_based: dict[str, Counter[str]] = defaultdict(Counter)
    missing_counts = [0] * len(OUTPUT_COLUMNS)
    unknown_label_counts: dict[str, Counter[str]] = defaultdict(Counter)

    min_date = ""
    max_date = ""

    with (
        paths["collisions"].open("r", encoding="utf-8-sig", newline="") as fin,
        output_path.open("w", encoding="utf-8", newline="") as fout,
    ):
        reader = csv.reader(fin)
        header = next(reader)
        col_i = {name: header.index(name) for name in header}

        writer = csv.writer(fout)
        writer.writerow(OUTPUT_COLUMNS)

        day_map = lookup[("collision", "day_of_week")]

        for row in reader:
            raw_col_rows += 1
            cid = row[col_i["collision_index"]].strip()
            if cid in seen_cids:
                duplicate_cids += 1
            seen_cids.add(cid)

            # Date & derived calendar fields
            raw_date = row[col_i["date"]].strip()
            if raw_date in {"", "NULL"}:
                iso_date = year_str = month_str = weekday_str = ""
            else:
                parsed_date = dt.datetime.strptime(raw_date, "%d/%m/%Y").date()
                iso_date = parsed_date.isoformat()
                year_str = str(parsed_date.year)
                month_str = str(parsed_date.month)
                weekday_str = parsed_date.strftime("%A")
                if not min_date or iso_date < min_date:
                    min_date = iso_date
                if not max_date or iso_date > max_date:
                    max_date = iso_date

                raw_cyear = row[col_i["collision_year"]].strip()
                if raw_cyear and raw_cyear != year_str:
                    year_mismatch += 1
                raw_dow = row[col_i["day_of_week"]].strip()
                if raw_dow not in MISSING_TOKENS:
                    if day_map.get(raw_dow) != weekday_str:
                        weekday_mismatch += 1

            # Time & derived hour
            raw_time = row[col_i["time"]].strip()
            if raw_time in {"", "NULL"}:
                time_str = ""
                hour_str = ""
            else:
                parts = raw_time.split(":")
                hour_val = int(parts[0])
                if not 0 <= hour_val <= 23:
                    raise ValueError(f"Invalid time '{raw_time}' for collision {cid}")
                time_str = f"{hour_val:02d}:{int(parts[1]):02d}"
                hour_str = str(hour_val)

            # Coordinates & Local Authority
            raw_lat = row[col_i["latitude"]].strip()
            lat_str = "" if raw_lat in {"", "NULL"} else raw_lat
            raw_lon = row[col_i["longitude"]].strip()
            lon_str = "" if raw_lon in {"", "NULL"} else raw_lon
            raw_la = row[col_i["local_authority_ons_district"]].strip()
            la_str = "" if raw_la in MISSING_TOKENS else raw_la

            # Speed limit (valid UK highway limits: 20..70)
            raw_speed = row[col_i["speed_limit"]].strip()
            if raw_speed in VALID_SPEED_LIMITS:
                speed_str = raw_speed
            else:
                if raw_speed not in {"", "NULL", "-1", "99"}:
                    speed_out_of_range[raw_speed] += 1
                speed_str = ""

            # Decode categorical collision fields
            decoded = {
                field: _decode(lookup, field, row[col_i[field]], unmapped_codes)
                for field in DECODED_COLLISION_FIELDS
                if field != "junction_detail"
            }
            # Restore junction_detail=99 only when historic=99 and harmonised=-1
            # per the official 2011_to_2024_conversion worksheet.
            raw_junc_hist = row[col_i["junction_detail_historic"]].strip()
            raw_junc = row[col_i["junction_detail"]].strip()
            if raw_junc_hist == "99" and raw_junc == "-1":
                raw_junc = "99"
                junc_restored_99 += 1
            decoded["junction_detail"] = _decode(
                lookup, "junction_detail", raw_junc, unmapped_codes
            )

            n_veh_str = row[col_i["number_of_vehicles"]].strip()
            n_cas_str = row[col_i["number_of_casualties"]].strip()
            n_veh = int(n_veh_str)
            n_cas = int(n_cas_str)

            # Left-join vehicle aggregates
            v_bucket = veh_agg.get(cid)
            if v_bucket is None:
                unmatched_col_no_veh += 1
                v_vals = [""] * len(VEHICLE_AGG_COLS)
            else:
                v_total = v_bucket[0]
                v_cats = v_bucket[1:]
                if v_total != n_veh:
                    veh_count_mismatch += 1
                if sum(v_cats) != v_total:
                    veh_sum_mismatch += 1
                total_hgv += v_cats[hgv_pos]
                if year_str == "2025":
                    hgv_2025 += v_cats[hgv_pos]
                v_vals = [str(v) for v in v_cats]

            # Left-join casualty aggregates
            c_bucket = cas_agg.get(cid)
            if c_bucket is None:
                unmatched_col_no_cas += 1
                c_vals = [""] * len(CASUALTY_AGG_COLS)
            else:
                c_total, c_fat, c_ser, c_sli, c_ped = c_bucket
                if c_total != n_cas:
                    cas_count_mismatch += 1
                if (c_fat + c_ser + c_sli) != c_total:
                    cas_sum_mismatch += 1
                expected_sev = (
                    "Fatal" if c_fat > 0 else ("Serious" if c_ser > 0 else "Slight")
                )
                if decoded["collision_severity"] != expected_sev:
                    severity_consistency_mismatch += 1
                c_vals = [str(c_fat), str(c_ser), str(c_sli), str(c_ped)]

            out_row = [
                cid,
                iso_date,
                time_str,
                year_str,
                month_str,
                weekday_str,
                hour_str,
                lat_str,
                lon_str,
                la_str,
                decoded["collision_severity"],
                decoded["collision_injury_based"],
                speed_str,
                decoded["road_type"],
                decoded["junction_detail"],
                decoded["junction_control"],
                decoded["weather_conditions"],
                decoded["light_conditions"],
                decoded["road_surface_conditions"],
                decoded["urban_or_rural_area"],
                n_veh_str,
                n_cas_str,
                *v_vals,
                *c_vals,
            ]
            writer.writerow(out_row)

            # Collect validation & summary statistics
            year_counts[year_str] += 1
            year_severity[year_str][decoded["collision_severity"] or "<MISSING>"] += 1
            year_injury_based[year_str][
                decoded["collision_injury_based"] or "<MISSING>"
            ] += 1

            for idx, val in enumerate(out_row):
                if val == "":
                    missing_counts[idx] += 1
                elif "unknown" in val.lower() or val == "Unallocated":
                    unknown_label_counts[OUTPUT_COLUMNS[idx]][val] += 1

    if raw_col_rows != RAW_FILES["collisions"]["expected_rows"]:
        raise ValueError(
            f"Unexpected collisions row count: expected {RAW_FILES['collisions']['expected_rows']}, got {raw_col_rows}"
        )
    if unmapped_codes:
        raise ValueError(f"Unmapped categorical codes found: {dict(unmapped_codes)}")

    veh_only_cids = len(set(veh_agg) - seen_cids)
    cas_only_cids = len(set(cas_agg) - seen_cids)
    file_size_mb = output_path.stat().st_size / (1024 * 1024)

    print("\n=== BUILD & VALIDATION REPORT ===")
    print("Verified raw inputs:")
    for key, (digest, size_bytes) in verified_inputs.items():
        print(f"  {key:11s}: {RAW_FILES[key]['filename']} ({size_bytes:,} bytes, sha256={digest})")
    print(f"Output path: {output_path} ({file_size_mb:.2f} MB)")
    print(f"Raw table rows -> Collisions: {raw_col_rows:,} | Vehicles: {raw_veh_rows:,} | Casualties: {raw_cas_rows:,}")
    print(f"Final dimensions: {raw_col_rows:,} rows x {len(OUTPUT_COLUMNS)} columns")
    print(f"Unique collision_index count: {len(seen_cids):,} (duplicates: {duplicate_cids})")
    print(f"Date coverage: {min_date} to {max_date}")
    print("Rows by year:", dict(sorted(year_counts.items())))
    print("\n--- Audit Corrections Summary ---")
    print(f"Total vehicles_hgv (codes 20, 21): {total_hgv:,} | 2025 vehicles_hgv: {hgv_2025:,}")
    print(f"Code 98 reclassified to vehicles_other: {code98_total:,} vehicles across {code98_collisions:,} collisions")
    print(f"junction_detail restored from historic 99 where harmonised was -1: {junc_restored_99:,}")
    print("\n--- Join Cardinality & Unmatched Records ---")
    print(f"1:1 collision cardinality preserved (output == collisions): {raw_col_rows == len(seen_cids)}")
    print(f"Collisions unmatched in Vehicles: {unmatched_col_no_veh}")
    print(f"Vehicles collision_index unmatched in Collisions: {veh_only_cids}")
    print(f"Collisions unmatched in Casualties: {unmatched_col_no_cas}")
    print(f"Casualties collision_index unmatched in Collisions: {cas_only_cids}")
    print("\n--- Count Reconciliation & Consistency ---")
    print(f"Vehicle count mismatches (number_of_vehicles vs vehicle rows): {veh_count_mismatch}")
    print(f"Vehicle category sum mismatches: {veh_sum_mismatch}")
    print(f"Casualty count mismatches (number_of_casualties vs casualty rows): {cas_count_mismatch}")
    print(f"Casualty severity sum mismatches: {cas_sum_mismatch}")
    print(f"Derived year vs collision_year mismatches: {year_mismatch}")
    print(f"Derived weekday vs day_of_week mismatches: {weekday_mismatch}")
    print(f"Collision severity vs max casualty severity mismatches: {severity_consistency_mismatch}")
    if speed_out_of_range:
        print(f"Out-of-range speed_limit values converted to missing: {dict(speed_out_of_range)}")

    print("\n--- Severity & Injury-Based Reporting by Year ---")
    for yr in sorted(year_counts):
        sev_str = ", ".join(f"{k}: {v:,}" for k, v in sorted(year_severity[yr].items()))
        inj_str = ", ".join(f"{k}: {v:,}" for k, v in sorted(year_injury_based[yr].items()))
        print(f"  {yr} (n={year_counts[yr]:,}): severity=[{sev_str}] | injury_based=[{inj_str}]")

    print("\n--- Missing Values by Output Column ---")
    for name, miss in zip(OUTPUT_COLUMNS, missing_counts):
        pct = 100.0 * miss / raw_col_rows if raw_col_rows else 0.0
        extra = ""
        if name in unknown_label_counts:
            unk_str = ", ".join(f"{k}={v:,}" for k, v in sorted(unknown_label_counts[name].items()))
            extra = f" | coded unknown/unallocated: {unk_str}"
        print(f"  {name:32s}: {miss:7,d} ({pct:6.3f}%){extra}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=DEFAULT_RAW_DIR,
        help="Directory holding raw STATS19 CSVs and XLSX data guide",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Path for output analysis-ready CSV",
    )
    parser.add_argument(
        "--download",
        action="store_true",
        help="Download missing raw STATS19 files before verification",
    )
    parser.add_argument(
        "--force-download",
        action="store_true",
        help="Re-download raw STATS19 files even if present locally",
    )
    args = parser.parse_args()
    build_dataset(
        args.raw_dir,
        args.output,
        download=args.download,
        force_download=args.force_download,
    )


if __name__ == "__main__":
    main()

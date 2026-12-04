#!/usr/bin/env python3
"""Build baby_names_1996_2025.csv from the ONS workbook
"Baby names in England and Wales: 1996 to 2025" (released 9 July 2026).

Usage: python build_dataset.py [--workbook raw/babynames1996to2025.xlsx] [--out-dir .]
Downloads the workbook if it is missing, writes the CSV and dataset-metadata.json,
prints validation results and SHA-256 hashes, and exits 1 if a check fails.
"""
import argparse, hashlib, json, sys, urllib.request
from pathlib import Path

import openpyxl
import pandas as pd

URL = ("https://www.ons.gov.uk/file?uri=/peoplepopulationandcommunity/birthsdeathsandmarriages/"
       "livebirths/datasets/babynamesinenglandandwalesfrom1996/1996to2025/babynames1996to2025.xlsx")
SHEETS = {"Table_1": "girl", "Table_2": "boy"}
YEARS = range(1996, 2026)
OUTPUT = "baby_names_1996_2025.csv"
SUPPRESSED = "[x]"  # ONS marker "not available" (counts of 2 or fewer are redacted; the workbook gives no finer definition)
WORKBOOK_SHA256 = "bf7b10486ab20d0b32e4bc87385112f4555210f61e34eaac3574a0d8a658c0d4"  # babynames1996to2025.xlsx, retrieved 4 December 2026

COLUMNS = {
    "name": ("string", "First name exactly as spelled at birth registration (ONS counts different spellings separately)."),
    "sex": ("string", "'girl' (ONS Table 1) or 'boy' (ONS Table 2)."),
    "year": ("numeric", "Calendar year in which the births occurred, 1996–2025."),
    "count": ("numeric", "Number of live births given this name in the year, as published (always 3 or more; smaller counts are redacted by ONS)."),
    "rank": ("numeric", "Rank published by ONS for this name, sex and year (1 = most popular; tied counts share a rank)."),
    "name_length": ("numeric", "Number of characters in the name as published, including any hyphens, apostrophes or spaces. Derived in this dataset."),
    "decade": ("string", "Decade of the year, e.g. '1990s'. Derived in this dataset."),
}


def check(failures, ok, label, detail=""):
    print(f"  [{'PASS' if ok else 'FAIL'}] {label}" + (f" — {detail}" if detail else ""))
    if not ok:
        failures.append(label)


def read_sheet(ws):
    rows = list(ws.iter_rows(min_row=5, values_only=True))
    header = [h for h in rows[0] if h is not None]
    body = [r[:len(header)] for r in rows[1:] if r and r[0] is not None]
    return header, body


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workbook", type=Path, default=Path("raw/babynames1996to2025.xlsx"))
    ap.add_argument("--out-dir", type=Path, default=Path("."))
    a = ap.parse_args()
    if not a.workbook.exists():
        a.workbook.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(URL, a.workbook)
    fails = []
    digest = hashlib.sha256(a.workbook.read_bytes()).hexdigest()
    check(fails, digest == WORKBOOK_SHA256, "Workbook SHA-256 matches the audited edition", digest)
    if fails:
        print("Stopping: the workbook differs from the audited edition. Nothing was written.")
        return 1
    a.out_dir.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.load_workbook(a.workbook, read_only=True, data_only=True)

    print("Source checks")
    expected_header = ["Name"] + [f"{y} {k}" for y in sorted(YEARS, reverse=True) for k in ("Rank", "Count")]
    records, source_cells = [], {}
    for sheet, sex in SHEETS.items():
        header, body = read_sheet(wb[sheet])
        check(fails, header == expected_header, f"{sheet} header is Name + Rank/Count for 2025…1996", f"{len(header)} columns")
        names = [r[0] for r in body]
        dup = sorted({n for n in names if names.count(n) > 1})
        print(f"  [INFO] {sheet}: {len(names)} name rows; names listed more than once: {dup}")
        bad = {v for r in body for v in r[1:] if not (isinstance(v, int) or v == SUPPRESSED)}
        check(fails, not bad, f"{sheet} cells are whole numbers or '{SUPPRESSED}' only", str(bad) if bad else "")
        for r in body:
            for i, y in enumerate(sorted(YEARS, reverse=True)):
                rank, count = r[1 + 2 * i], r[2 + 2 * i]
                if (rank == SUPPRESSED) != (count == SUPPRESSED):
                    fails.append(f"rank/count mismatch {sex} {r[0]} {y}")
                if count != SUPPRESSED:
                    records.append((r[0], sex, y, count, rank))
                    source_cells[(sex, y)] = source_cells.get((sex, y), 0) + 1
    check(fails, not any(f.startswith("rank/count mismatch") for f in fails),
          "Each rank/count pair holds two published numbers or two '[x]' markers")

    df = pd.DataFrame(records, columns=["name", "sex", "year", "count", "rank"])
    # The workbook repeats some name rows. Identical (name, sex, year, count, rank) records are the
    # same published figure listed twice and are kept once; conflicting duplicates would fail below.
    exact = df[df.duplicated()]
    check(fails, len(exact) <= 1, "Duplicate source records are exact copies (kept once)",
          "; ".join(f"{r.sex} '{r.name}' {r.year}" for r in exact.itertuples()) or "none")
    df = df.drop_duplicates()
    for r in exact.itertuples():
        source_cells[(r.sex, r.year)] -= 1
    df["name_length"] = df["name"].str.len()
    df["decade"] = (df["year"] // 10 * 10).astype(str) + "s"
    df = df.sort_values(["year", "sex", "rank", "name"], kind="stable").reset_index(drop=True)

    print("\nOutput checks")
    check(fails, not df.duplicated(["name", "sex", "year"]).any(), "name–sex–year keys are unique", f"{len(df)} rows")
    per = df.groupby(["sex", "year"]).size().to_dict()
    check(fails, per == source_cells, "Rows per sex and year equal published (non-redacted) cells in the workbook, less exact duplicates",
          f"{len(per)} sex-year groups")
    check(fails, int(df["count"].min()) >= 3, "Every published count is 3 or more (redaction threshold respected)",
          f"min {df['count'].min()}")
    # Published ranks are kept as given; they must be consistent with counts:
    # within a sex-year, a higher count never has a worse rank, and equal counts share a rank.
    ok = True
    for (_, _), g in df.groupby(["sex", "year"]):
        g = g.sort_values("count", ascending=False)
        ok &= bool(g["rank"].is_monotonic_increasing) and bool((g.groupby("count")["rank"].nunique() == 1).all())
        ok &= int(g["rank"].min()) == 1
    check(fails, ok, "Published ranks follow the counts (ties share a rank, rank 1 is the highest count)")

    csv = a.out_dir / OUTPUT
    df.to_csv(csv, index=False, lineterminator="\n")
    back = pd.read_csv(csv, keep_default_na=False, na_values=[""], dtype={"name": str})
    check(fails, back.equals(df), "CSV round-trip preserves every value, including names such as 'NA'")
    # Independent re-read: compare every output row with the workbook cells
    # A name may be listed on more than one worksheet row (e.g. girls' "True"), so keep every row.
    src = {}
    for sheet, sex in SHEETS.items():
        for r in read_sheet(wb[sheet])[1]:
            src.setdefault((sex, r[0]), []).append(r)
    ok = all(any(r[1 + 2 * (2025 - y)] == rk and r[2 + 2 * (2025 - y)] == c for r in src[(s, n)])
             for n, s, y, c, rk in back[["name", "sex", "year", "count", "rank"]].itertuples(index=False))
    check(fails, ok, "Every output row matches a published rank and count cell in the workbook")
    top = back[(back.year == 2025) & (back["rank"] == 1)].set_index("sex")["name"].to_dict()
    print(f"\n  2025 rank 1: {top}")

    meta = {
        "title": "30 Years of Baby Names: England & Wales",
        "id": "zehrakamaci/baby-names-england-wales",
        "subtitle": "Every published first name for babies born 1996–2025, from ONS records",
        "description": (
            "Baby names given to live births registered in England and Wales, 1996–2025, from the Office for National "
            "Statistics workbook *Baby names in England and Wales: 1996 to 2025* (released 9 July 2026), reshaped into "
            f"one tidy table: {len(back):,} rows, one per name, sex and year.\n\n"
            "Names are exact spellings, so 'Mohammed' and 'Muhammad' are counted separately. ONS redacts counts of 2 or "
            "fewer. A name missing from a year has no published count: it may have had no recorded births or fewer than "
            "3, and the workbook does not distinguish the two. Absence is not zero. Scotland and Northern Ireland "
            "publish their own statistics and are not included.\n\n"
            "**Source and licence:** Office for National Statistics, © Crown copyright 2026, licensed under the Open "
            "Government Licence v3.0 (https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). "
            "Attribution: *Source: Office for National Statistics licensed under the Open Government Licence v3.0.* "
            "This dataset is a reshaped version of the original; it is not endorsed by ONS. See DATA_CARD.md."),
        "licenses": [{"name": "other"}],
        "keywords": ["united kingdom", "demographics", "beginner", "data visualization"],
        "expectedUpdateFrequency": "never",
        "userSpecifiedSources": (
            "Office for National Statistics, Baby names in England and Wales: 1996 to 2025 (babynames1996to2025.xlsx, "
            "released 9 July 2026; retrieved 4 December 2026), "
            "https://www.ons.gov.uk/peoplepopulationandcommunity/birthsdeathsandmarriages/livebirths/datasets/babynamesinenglandandwalesfrom1996. "
            "Open Government Licence v3.0. Crown copyright 2026."),
        "resources": [
            {"path": OUTPUT, "description": "Tidy table of published baby names in England and Wales, one row per name, sex and year, 1996–2025.",
             "schema": {"fields": [{"name": k, "title": v[1], "description": v[1], "type": v[0]} for k, v in COLUMNS.items()]}},
            {"path": "build_dataset.py", "description": "Script that downloads the ONS workbook, reshapes and validates it, and writes the CSV and the Kaggle metadata file."},
            {"path": "DATA_CARD.md", "description": "Data card: source, licence and attribution, coverage, method, validation and limitations."},
            {"path": "starter_notebook.ipynb", "description": "Short starter notebook with three charts: name popularity over time, top names, and changes across decades."},
        ],
    }
    (a.out_dir / "dataset-metadata.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    check(fails, 6 <= len(meta["title"]) <= 50 and 20 <= len(meta["subtitle"]) <= 80
          and list(back.columns) == list(COLUMNS), "Kaggle title/subtitle lengths and all seven columns described")

    print(f"\nOutput: {back.shape[0]} rows × {back.shape[1]} columns; "
          f"{back.groupby('sex').size().to_dict()}; {back['name'].nunique()} distinct names")
    for p in [csv, a.out_dir / "dataset-metadata.json"]:
        print(f"  sha256 {hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}")
    print(f"\n{len(fails)} check(s) FAILED: {fails[:5]}" if fails else "\nAll validation checks passed.")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())

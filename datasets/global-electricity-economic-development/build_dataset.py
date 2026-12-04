#!/usr/bin/env python3
"""Build global_electricity_economics.csv.

Combines Ember's yearly global electricity data (July 2026 download format)
with four World Bank WDI indicators, at one row per country (ISO3) and year,
from 2000 onwards.

Usage:
    python build_dataset.py [--out-dir .] [--cache-dir raw] [--refresh]

Raw downloads are cached in --cache-dir so a rebuild is reproducible against
the same source snapshot; pass --refresh to download fresh copies.
The script exits with status 1 if any validation check fails.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

# --------------------------------------------------------------------------
# Configuration
# --------------------------------------------------------------------------
EMBER_PAGE = "https://ember-energy.org/data/yearly-electricity-data/"
EMBER_CSV = (
    "https://files.ember-energy.org/public-downloads/generation/outputs/"
    "release_generation_yearly_global.csv"
)
WB_API = "https://api.worldbank.org/v2"
START_YEAR = 2000
OUTPUT_NAME = "global_electricity_economics.csv"

# Ember July 2026 format: one row per area, year and electricity source,
# metrics as columns.
EMBER_COLUMNS = [
    "Area", "ISO 3 code", "Year", "Area type", "Electricity source",
    "Is aggregated source", "Generation (TWh)", "Generation YoY change (TWh)",
    "Generation YoY change (%)", "Share of generation (%)",
    "Share of generation YoY change (% points)", "Capacity (GW)",
    "Emissions (MtCO2e)", "Emissions YoY change (MtCO2e)",
    "Emissions YoY change (%)", "Share of emissions (%)",
    "Emissions intensity (gCO2e/kWh)", "Continent", "Ember region",
    "EU member", "OECD member", "G20 member", "G7 member", "ASEAN member",
]
EMBER_COUNTRY_TYPE = "Country or economy"
EMBER_AREA_TYPES = {EMBER_COUNTRY_TYPE, "Region"}

# output column -> (Electricity source, Ember metric column, expected
# "Is aggregated source" flag). Each value is read directly from a single
# source row; nothing is summed across sources.
EMBER_MEASURES = {
    "total_generation_twh": ("Total generation", "Generation (TWh)", True),
    "demand_twh": ("Demand", "Generation (TWh)", True),
    "coal_generation_twh": ("Coal", "Generation (TWh)", False),
    "gas_generation_twh": ("Gas", "Generation (TWh)", False),
    "nuclear_generation_twh": ("Nuclear", "Generation (TWh)", False),
    "hydro_generation_twh": ("Hydro", "Generation (TWh)", False),
    "wind_generation_twh": ("Wind", "Generation (TWh)", False),
    "solar_generation_twh": ("Solar", "Generation (TWh)", False),
    "total_capacity_gw": ("Total generation", "Capacity (GW)", True),
    "wind_capacity_gw": ("Wind", "Capacity (GW)", False),
    "solar_capacity_gw": ("Solar", "Capacity (GW)", False),
    "renewables_share_pct": ("Renewables", "Share of generation (%)", True),
    "fossil_share_pct": ("Fossil", "Share of generation (%)", True),
    "power_sector_emissions_mtco2e": ("Total generation", "Emissions (MtCO2e)", True),
    "carbon_intensity_gco2e_per_kwh": (
        "Total generation", "Emissions intensity (gCO2e/kWh)", True),
}

WB_INDICATORS = {
    "NY.GDP.MKTP.CD": "gdp_current_usd",
    "NY.GDP.PCAP.KD": "gdp_per_capita_constant_usd",
    "NY.GDP.MKTP.KD.ZG": "gdp_growth_pct",
    "SP.POP.TOTL": "population",
    "EG.ELC.ACCS.ZS": "electricity_access_pct",
    "NV.IND.TOTL.ZS": "industry_value_added_pct_gdp",
}

KEY = ["iso3", "year"]

session = requests.Session()
session.headers["User-Agent"] = "global-electricity-economics-builder/1.0"


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
class Checks:
    """Collects validation results and prints them."""

    def __init__(self) -> None:
        self.failures: list[str] = []

    def check(self, ok: bool, label: str, detail: str = "") -> bool:
        status = "PASS" if ok else "FAIL"
        print(f"  [{status}] {label}" + (f" — {detail}" if detail else ""))
        if not ok:
            self.failures.append(label)
        return ok


def get(url: str, params: dict | None = None, retries: int = 4) -> requests.Response:
    for attempt in range(1, retries + 1):
        try:
            r = session.get(url, params=params, timeout=180)
            r.raise_for_status()
            return r
        except requests.RequestException as exc:  # pragma: no cover - network
            if attempt == retries:
                raise
            wait = 2 ** attempt
            print(f"    retrying {url} after error: {exc} (wait {wait}s)")
            time.sleep(wait)
    raise RuntimeError("unreachable")


def cached_json(path: Path, refresh: bool, fetch) -> object:
    if path.exists() and not refresh:
        return json.loads(path.read_text(encoding="utf-8"))
    data = fetch()
    path.write_text(json.dumps(data), encoding="utf-8")
    return data


def wb_paged(endpoint: str, params: dict) -> tuple[dict, list]:
    """Fetch every page of a World Bank API v2 JSON endpoint."""
    params = {**params, "format": "json", "per_page": 20000, "page": 1}
    first = get(f"{WB_API}/{endpoint}", params).json()
    if not isinstance(first, list) or len(first) < 2:
        raise RuntimeError(f"Unexpected World Bank response for {endpoint}: {first}")
    meta, rows = first[0], list(first[1] or [])
    for page in range(2, int(meta["pages"]) + 1):
        nxt = get(f"{WB_API}/{endpoint}", {**params, "page": page}).json()
        rows.extend(nxt[1] or [])
    if len(rows) != int(meta["total"]):
        raise RuntimeError(f"{endpoint}: got {len(rows)} rows, expected {meta['total']}")
    return meta, rows


def same_values(a: pd.Series, b: pd.Series) -> bool:
    """Exact equality with NaN == NaN, aligned on index."""
    a, b = a.align(b)
    both_nan = a.isna() & b.isna()
    return bool(((a == b) | both_nan).all())


# --------------------------------------------------------------------------
# Ember
# --------------------------------------------------------------------------
def load_ember(cache: Path, refresh: bool, checks: Checks) -> tuple[pd.DataFrame, dict]:
    path = cache / "ember_yearly_global.csv"
    info = {"url": EMBER_CSV}
    if refresh or not path.exists():
        print(f"Downloading Ember CSV: {EMBER_CSV}")
        r = get(EMBER_CSV)
        path.write_bytes(r.content)
        info["last_modified"] = r.headers.get("Last-Modified")
        (cache / "ember_last_modified.txt").write_text(str(info["last_modified"]))
    elif (cache / "ember_last_modified.txt").exists():
        info["last_modified"] = (cache / "ember_last_modified.txt").read_text()

    # keep_default_na=False so that genuine strings such as "NA" are not
    # silently turned into missing values; only empty cells are missing.
    raw = pd.read_csv(path, keep_default_na=False, na_values=[""], low_memory=False)
    info["raw_rows"] = len(raw)

    print("\nEmber source checks")
    checks.check(list(raw.columns) == EMBER_COLUMNS,
                 "Ember columns match July 2026 schema",
                 f"{len(raw.columns)} columns")
    if list(raw.columns) != EMBER_COLUMNS:
        missing = set(EMBER_COLUMNS) - set(raw.columns)
        extra = set(raw.columns) - set(EMBER_COLUMNS)
        print(f"    missing={sorted(missing)} extra={sorted(extra)}")
        raise SystemExit("Ember schema differs from the July 2026 format; aborting.")

    types = set(raw["Area type"].dropna().unique())
    checks.check(types <= EMBER_AREA_TYPES, "Ember area types recognised", str(sorted(types)))

    flags = raw.groupby("Electricity source")["Is aggregated source"].unique()
    for col, (src, _metric, agg) in EMBER_MEASURES.items():
        ok = src in flags.index and list(flags[src]) == [agg]
        checks.check(ok, f"'{src}' aggregated flag is {agg}", col)

    country = raw[raw["Area type"] == EMBER_COUNTRY_TYPE].copy()
    region = raw[raw["Area type"] != EMBER_COUNTRY_TYPE]
    iso_ok = country["ISO 3 code"].astype("string").str.fullmatch(r"[A-Z]{3}").fillna(False)
    checks.check(bool(iso_ok.all()), "Every country row has a valid ISO3 code",
                 f"{(~iso_ok).sum()} invalid")
    checks.check(region["ISO 3 code"].isna().all(), "Region (aggregate) rows carry no ISO3 code",
                 f"{region['Area'].nunique()} aggregate areas excluded")
    checks.check(country.groupby("ISO 3 code")["Area"].nunique().max() == 1
                 and country.groupby("Area")["ISO 3 code"].nunique().max() == 1,
                 "Ember area name ↔ ISO3 is one-to-one")
    dup = country.duplicated(["ISO 3 code", "Year", "Electricity source"]).sum()
    checks.check(dup == 0, "No duplicate (ISO3, year, source) rows in Ember", f"{dup} duplicates")

    country = country[country["Year"] >= START_YEAR].rename(
        columns={"ISO 3 code": "iso3", "Year": "year"})
    info["aggregate_areas"] = sorted(region["Area"].unique())
    # Ember's own World totals, kept only for a coverage diagnostic.
    world = region[(region["Area"] == "World")
                   & (region["Electricity source"] == "Total generation")]
    info["world_generation"] = world.set_index("Year")["Generation (TWh)"]
    return country, info


def reshape_ember(country: pd.DataFrame, checks: Checks) -> pd.DataFrame:
    # Spine: every country-year present in Ember (any source), 2000 onwards.
    attrs = (country.groupby(KEY, as_index=False)
             .agg(country=("Area", "first"), continent=("Continent", "first"),
                  ember_region=("Ember region", "first")))
    const = country.groupby("iso3")[["Continent", "Ember region"]].nunique(dropna=True)
    checks.check(bool((const <= 1).all().all()),
                 "Continent and Ember region constant within each country")

    panel = attrs
    for col, (src, metric, _agg) in EMBER_MEASURES.items():
        part = country.loc[country["Electricity source"] == src, KEY + [metric]]
        part = part.rename(columns={metric: col})
        panel = panel.merge(part, on=KEY, how="left", validate="one_to_one")
    return panel


# --------------------------------------------------------------------------
# World Bank
# --------------------------------------------------------------------------
def load_world_bank(cache: Path, refresh: bool, end_year: int,
                    checks: Checks) -> tuple[pd.DataFrame, set, dict]:
    print("\nWorld Bank source checks")
    countries = cached_json(cache / "wb_countries.json", refresh,
                            lambda: wb_paged("country", {})[1])
    cdf = pd.DataFrame({
        "iso3": [c["id"] for c in countries],
        "region": [c["region"]["value"] for c in countries],
    })
    aggregates = set(cdf.loc[cdf["region"].str.strip() == "Aggregates", "iso3"])
    economies = set(cdf.loc[cdf["region"].str.strip() != "Aggregates", "iso3"])
    checks.check(len(aggregates) > 0 and not (aggregates & economies),
                 "World Bank aggregates identified and disjoint from economies",
                 f"{len(economies)} economies, {len(aggregates)} aggregates")

    frames, meta_info = [], {}
    for code, col in WB_INDICATORS.items():
        def fetch(code=code):
            meta, rows = wb_paged(f"country/all/indicator/{code}",
                                  {"date": f"{START_YEAR}:{end_year}"})
            md = get(f"{WB_API}/sources/2/series/{code}/metadata",
                     {"format": "json"}).json()
            fields = {m["id"]: m["value"] for m in
                      md["source"][0]["concept"][0]["variable"][0]["metatype"]}
            keep = ["Indicatorname", "Unitofmeasure", "License_Type", "License_URL", "Source"]
            return {"meta": meta, "rows": rows,
                    "series_meta": {k: fields.get(k) for k in keep}}
        blob = cached_json(cache / f"wb_{code}.json", refresh, fetch)
        rows = blob["rows"]
        df = pd.DataFrame({
            "iso3": [r["countryiso3code"] for r in rows],
            "year": [int(r["date"]) for r in rows],
            col: [r["value"] for r in rows],
        })
        df[col] = pd.to_numeric(df[col], errors="coerce")
        df = df[df["iso3"].isin(economies)]
        dup = df.duplicated(KEY).sum()
        checks.check(dup == 0, f"{code}: no duplicate (ISO3, year) after excluding aggregates",
                     f"{len(df)} economy-year rows, {df[col].notna().sum()} non-missing")
        frames.append(df.set_index(KEY))
        meta_info[code] = {"column": col, "lastupdated": blob["meta"].get("lastupdated"),
                           **blob["series_meta"]}

    wb = pd.concat(frames, axis=1, join="outer").reset_index()
    checks.check(not wb.duplicated(KEY).any(), "World Bank wide table unique on (ISO3, year)")
    return wb, aggregates, meta_info


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out-dir", default=".", type=Path)
    ap.add_argument("--cache-dir", default="raw", type=Path)
    ap.add_argument("--refresh", action="store_true", help="re-download all sources")
    args = ap.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    args.cache_dir.mkdir(parents=True, exist_ok=True)
    checks = Checks()

    ember_country, ember_info = load_ember(args.cache_dir, args.refresh, checks)
    panel = reshape_ember(ember_country, checks)
    end_year = int(panel["year"].max())
    wb, wb_aggregates, wb_meta = load_world_bank(args.cache_dir, args.refresh,
                                                 max(end_year, START_YEAR), checks)

    # ---- Merge on ISO3 + year only (never on names) ----------------------
    print("\nMerge checks")
    try:
        merged = panel.merge(wb, on=KEY, how="left", validate="one_to_one", indicator=True)
        one_to_one = True
    except pd.errors.MergeError as exc:
        print(f"    {exc}")
        one_to_one = False
    checks.check(one_to_one, "Merge cardinality is one-to-one (pandas validate)")
    if not one_to_one:
        raise SystemExit("Merge is not one-to-one; aborting.")
    merged["wb_match"] = merged["_merge"].eq("both")
    merged = merged.drop(columns="_merge")

    wb_cols = list(WB_INDICATORS.values())
    merged["population"] = merged["population"].round().astype("Int64")
    out_cols = (["country", "iso3", "year", "continent", "ember_region"]
                + list(EMBER_MEASURES) + wb_cols + ["wb_match"])
    out = merged[out_cols].sort_values(KEY).reset_index(drop=True)

    checks.check(len(out) == len(panel), "Row count preserved by left join",
                 f"{len(out)} rows")
    checks.check(not out.duplicated(KEY).any(), "Output unique on (iso3, year)")
    checks.check(not out["iso3"].isin(wb_aggregates).any(),
                 "No World Bank aggregate codes in output")
    checks.check(out["iso3"].notna().all() and (out["year"] >= START_YEAR).all(),
                 f"All rows have ISO3 and year ≥ {START_YEAR}")

    # ---- Source-to-output consistency -----------------------------------
    print("\nSource-to-output consistency")
    raw_keys = set(map(tuple, ember_country[KEY].drop_duplicates().to_numpy()))
    out_keys = set(map(tuple, out[KEY].to_numpy()))
    checks.check(raw_keys == out_keys, "Output keys equal Ember country-year keys (2000+)")
    o = out.set_index(KEY)
    for col, (src, metric, _agg) in EMBER_MEASURES.items():
        s = ember_country.loc[ember_country["Electricity source"] == src].set_index(KEY)[metric]
        s = s.reindex(o.index)
        checks.check(same_values(o[col], s),
                     f"{col} identical to Ember '{src}' / '{metric}'",
                     f"{o[col].notna().sum()} non-missing")
    wbi = wb.set_index(KEY)
    for col in wb_cols:
        expected = wbi[col].reindex(o.index)
        got = o[col].astype("float64")
        checks.check(same_values(got, expected.astype("float64")),
                     f"{col} identical to World Bank API values",
                     f"{got.notna().sum()} non-missing")

    # Informational internal-consistency diagnostics (data are not altered).
    print("\nInternal-consistency diagnostics (informational)")
    ok = o["total_generation_twh"] > 0
    implied = (o["power_sector_emissions_mtco2e"] / o["total_generation_twh"] * 1000)[ok]
    diff = (implied - o.loc[ok, "carbon_intensity_gco2e_per_kwh"]).abs()
    print(f"  emissions/generation vs reported intensity: median |Δ| "
          f"{diff.median():.3f} g/kWh, 99th pct {diff.quantile(.99):.3f}, max {diff.max():.3f}")
    s = (o["renewables_share_pct"] + o["fossil_share_pct"])
    print(f"  renewables + fossil share: min {s.min():.2f}%, max {s.max():.2f}% "
          "(remainder is nuclear; not expected to equal 100)")
    over = o[s > 100.5]
    print(f"  rows where renewables + fossil share > 100.5%: {len(over)} "
          f"(max total generation in these rows {over['total_generation_twh'].max()} TWh)")

    # ---- Coverage report -------------------------------------------------
    ratio = (out.groupby("year")["total_generation_twh"].sum()
             / ember_info["world_generation"]).dropna()
    print("  sum of country generation / Ember World total, by year: "
          + ", ".join(f"{y}: {r:.4f}" for y, r in ratio.items()))
    absent = {}
    for col, (src, _metric, _agg) in EMBER_MEASURES.items():
        keys = set(map(tuple, ember_country.loc[
            ember_country["Electricity source"] == src, KEY].to_numpy()))
        miss = o.index[o[col].isna()]
        absent[col] = (len(miss), sum(k not in keys for k in miss))
    print("  Ember missing cells (total / source row absent):")
    for col, (n, a) in absent.items():
        if n:
            print(f"    {col:34s} {n:5d} / {a:5d}")

    print("  zero capacity with positive generation that rounding cannot explain"
          " (generation / (8.76 h × 0.6) ≥ 0.005 GW):")
    for f, cap in [("solar", "solar_capacity_gw"), ("wind", "wind_capacity_gw"),
                   ("total", "total_capacity_gw")]:
        g = o[f"{f}_generation_twh"]
        bad = (g > 0) & (o[cap] == 0) & (g / (8.76 * 0.6) >= 0.005)
        print(f"    {cap:34s} {int(bad.sum()):5d}")

    print("  generation above capacity × 8,760 h (physically impossible), capacity > 0:")
    for f in ["total", "wind", "solar"]:
        cap, gen = o[f"{f}_capacity_gw"], o[f"{f}_generation_twh"]
        bad = (cap > 0) & (gen > cap * 8.76)
        print(f"    {f + '_capacity_gw':34s} {int(bad.sum()):5d} rows; "
              f"{int((bad & (cap >= 0.3)).sum())} with capacity ≥ 0.3 GW")
    ni_keys = set(map(tuple, ember_country.loc[
        ember_country["Electricity source"] == "Net imports", KEY].to_numpy()))
    print(f"  rows with no Ember net-imports row: "
          f"{sum(k not in ni_keys for k in o.index)}")

    print("\nCoverage")
    print(f"  Ember source: {ember_info.get('url')}  last-modified: "
          f"{ember_info.get('last_modified')}")
    for code, m in wb_meta.items():
        print(f"  WB {code}: lastupdated {m['lastupdated']}; unit '{m['Unitofmeasure']}'; "
              f"licence {m['License_Type']}")
    print(f"  Output dimensions: {out.shape[0]} rows × {out.shape[1]} columns")
    print(f"  Countries/economies: {out['iso3'].nunique()}; years {out['year'].min()}–"
          f"{out['year'].max()}")
    print("  Rows per year:", out.groupby("year").size().to_dict())
    unmatched = out[~out["wb_match"]]
    print(f"  Ember rows without a World Bank economy-year match: {len(unmatched)} "
          f"({unmatched['iso3'].nunique()} codes)")
    for iso, g in unmatched.groupby("iso3"):
        print(f"    {iso} {g['country'].iloc[0]}: {len(g)} rows "
              f"({g['year'].min()}–{g['year'].max()})")
    matched_all_missing = out["wb_match"] & out[wb_cols].isna().all(axis=1)
    print(f"  Matched rows where all WB values are missing: {matched_all_missing.sum()}")
    wb_only = set(wb.loc[wb[wb_cols].notna().any(axis=1), "iso3"]) - set(out["iso3"])
    print(f"  WB economies with data but absent from Ember (not added): {len(wb_only)} "
          f"{sorted(wb_only)}")
    print("\n  Missing values per column:")
    for c in out.columns:
        n = int(out[c].isna().sum())
        print(f"    {c:34s} {n:6d} ({n / len(out):6.1%})")

    # Write floats with Python's shortest round-trip representation so that
    # no source digits are lost (pandas' default writer can drop a digit).
    to_write = out.copy()
    for c in list(EMBER_MEASURES) + [c for c in wb_cols if c != "population"]:
        to_write[c] = out[c].map(lambda v: "" if pd.isna(v) else repr(float(v)))
    to_write.to_csv(args.out_dir / OUTPUT_NAME, index=False)
    # Round-trip check: re-read the written file and compare.
    back = pd.read_csv(args.out_dir / OUTPUT_NAME, keep_default_na=False, na_values=[""],
                       float_precision="round_trip")
    rt = all(same_values(back[c].astype("float64"), out[c].astype("float64"))
             for c in list(EMBER_MEASURES) + wb_cols)
    checks.check(rt and back.shape == out.shape, "CSV round-trip preserves values exactly")

    print(f"\nWrote {args.out_dir / OUTPUT_NAME}")
    if checks.failures:
        print(f"\n{len(checks.failures)} validation check(s) FAILED: {checks.failures}")
        return 1
    print("\nAll validation checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

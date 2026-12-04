"""Build survivor-free quarterly FDIC bank panel with strict +45d lag and censoring.

Key scientific guardrails:
1. Strict +45-day Call Report publication lag: features from quarter REPDTE are
   observable only at public_available_date = REPDTE + 45 days. Banks failing on
   or before REPDTE + 45 days are excluded from that prediction origin (NULL target
   + already_failed_by_pub_date flag).
2. Competing-risk merger censoring: banks that stop filing Call Reports before the
   horizon end without an official FDIC failure event (voluntary M&A/charter
   consolidation) are flagged (exited_merger_within_4q / 8q) and receive NULL
   targets rather than false "survived = 0" labels.
3. Right-censoring near snapshot end: quarters where REPDTE + 45d + horizon exceeds
   the snapshot max date receive NULL targets.
4. Basel III / CBLR & DEPUNINS missingness guard: NEVER impute missing DEPUNINS
   as 0; mask pre-2015 IDT1CER zero sentinels as NaN; preserve CBLR election flag.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import numpy as np
import pandas as pd

from .fdic_client import FDICClient, directory_size_bytes
from .schema import (
    BASEL_III_CET1_START,
    CBLR_START,
    HORIZON_4Q_DAYS,
    HORIZON_8Q_DAYS,
    LARGE_BANK_ASSET_THOUSANDS,
    MAX_LOCAL_BYTES,
    PUBLICATION_LAG_DAYS,
)


CBLR_NONREPORTING_RBC_COLUMNS = ("tier1_rbc_ratio", "cet1_ratio", "total_rbc_ratio")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _to_numeric(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce")


def _safe_div(num: pd.Series, den: pd.Series) -> pd.Series:
    den_clean = den.where(den > 0)
    return num / den_clean


def _first_event_per_cert(events: pd.DataFrame, panel_start: pd.Timestamp) -> pd.DataFrame:
    """One event per CERT: the earliest on/after panel_start, else the latest one before it."""
    in_window = events.loc[events["event_date"] >= panel_start].sort_values(["cert", "event_date"])
    in_window = in_window.drop_duplicates(subset=["cert"], keep="first")
    before = events.loc[
        (events["event_date"] < panel_start) & ~events["cert"].isin(in_window["cert"])
    ].sort_values(["cert", "event_date"])
    before = before.drop_duplicates(subset=["cert"], keep="last")
    return pd.concat([in_window, before], ignore_index=True)


def build_dim_bank(
    inst_df: pd.DataFrame,
    fail_df: pd.DataFrame,
    panel_start: str = "2001-01-01",
) -> pd.DataFrame:
    """Create canonical bank dimension table keyed by CERT.

    /api/failures mixes closures (RESTYPE == "FAILURE") with open-bank assistance
    (RESTYPE == "ASSISTANCE"). Only closures count as failures. Assistance is kept
    in its own columns so it can be reported, but it never sets failure_date.
    """
    inst = inst_df.copy()
    inst["cert"] = _to_numeric(inst["CERT"]).astype("Int64")
    inst = inst.dropna(subset=["cert"]).drop_duplicates(subset=["cert"], keep="last")
    inst["cert"] = inst["cert"].astype(np.int64)
    inst["institution_name"] = inst["NAME"].astype(str)
    inst["charter_class"] = inst["BKCLASS"].astype(str)
    inst["state"] = inst["STALP"].astype(str)
    inst["established_date"] = pd.to_datetime(inst["ESTYMD"], errors="coerce")
    inst["active_flag"] = (_to_numeric(inst["ACTIVE"]).fillna(0) == 1)
    inst["inactive_flag"] = (_to_numeric(inst["INACTIVE"]).fillna(0) == 1)
    inst["last_updated_date"] = pd.to_datetime(inst["DATEUPDT"], errors="coerce")

    start_ts = pd.Timestamp(panel_start)
    ev = fail_df.copy()
    ev["cert"] = _to_numeric(ev["CERT"]).astype("Int64")
    ev["event_date"] = pd.to_datetime(ev["FAILDATE"], format="mixed", errors="coerce")
    ev["restype"] = ev["RESTYPE"].astype(str).str.strip().str.upper()
    # Check types before dropping undated rows, so an unknown type can't slip through.
    unknown = sorted(set(ev["restype"]) - {"FAILURE", "ASSISTANCE"})
    if unknown:
        raise ValueError(f"Unexpected RESTYPE values in failures feed: {unknown}")
    ev = ev.dropna(subset=["cert", "event_date"]).copy()
    ev["cert"] = ev["cert"].astype(np.int64)

    fail = _first_event_per_cert(ev.loc[ev["restype"] == "FAILURE"], start_ts)
    fail = fail.rename(columns={"event_date": "failure_date"})
    fail["estimated_dif_loss_k"] = _to_numeric(fail["COST"])
    fail["qbf_asset_k"] = _to_numeric(fail["QBFASSET"])
    fail["qbf_dep_k"] = _to_numeric(fail["QBFDEP"])

    assist = _first_event_per_cert(ev.loc[ev["restype"] == "ASSISTANCE"], start_ts)
    assist = assist.rename(columns={"event_date": "assistance_date"})

    keep_inst = [
        "cert", "institution_name", "charter_class", "state",
        "established_date", "active_flag", "inactive_flag", "last_updated_date",
    ]
    keep_fail = ["cert", "failure_date", "estimated_dif_loss_k", "qbf_asset_k", "qbf_dep_k"]
    dim = inst[keep_inst].merge(fail[keep_fail], on="cert", how="outer")
    dim = dim.merge(assist[["cert", "assistance_date"]], on="cert", how="outer")
    dim["failed_ever"] = dim["failure_date"].notna()
    dim["assisted_ever"] = dim["assistance_date"].notna()
    return dim.sort_values("cert").reset_index(drop=True)


def build_fact_bank_quarter(
    fin_df: pd.DataFrame,
    dim_bank: pd.DataFrame,
    snapshot_date: Optional[pd.Timestamp] = None,
    lag_days: int = PUBLICATION_LAG_DAYS,
    horizon_4q_days: int = HORIZON_4Q_DAYS,
    horizon_8q_days: int = HORIZON_8Q_DAYS,
) -> pd.DataFrame:
    """Build quarterly panel with CAMELS ratios, missingness guards, and censored targets."""
    df = fin_df.copy()
    df["cert"] = _to_numeric(df["CERT"]).astype("Int64")
    df["repdte"] = pd.to_datetime(df["REPDTE"].astype(str), format="%Y%m%d", errors="coerce")
    df = df.dropna(subset=["cert", "repdte"]).copy()
    df["cert"] = df["cert"].astype(np.int64)
    df = df.sort_values(["cert", "repdte"]).drop_duplicates(subset=["cert", "repdte"], keep="last")

    # Convert numeric Call Report fields strictly without imputing missing values as 0.
    raw_map = {
        "ASSET": "asset_k",
        "DEP": "dep_k",
        "DEPINS": "depins_k",
        "DEPUNINS": "depunins_k",
        "COREDEP": "coredep_k",
        "EQ": "eq_k",
        "LNLSNET": "lnlsnet_k",
        "SC": "sc_k",
        "CHBAL": "chbal_k",
        "NAASSET": "naasset_k",
        "P9ASSET": "p9asset_k",
        "P3ASSET": "p3asset_k",
        "RBC1AAJ": "tier1_leverage_ratio",
        "IDT1RWAJR": "tier1_rbc_ratio",
        "IDT1CER": "cet1_ratio",
        "RBCRWAJ": "total_rbc_ratio",
        "CBLRIND": "cblr_ind_raw",
        "NCLNLSR": "noncurrent_loans_ratio",
        "EQV": "eqv_reported_pct",
        "ROA": "roa",
        "ROE": "roe",
        "NIMY": "nim",
        "EEFFR": "efficiency_ratio",
        "NETINC": "netinc_k",
    }
    for src, dst in raw_map.items():
        if src in df.columns:
            df[dst] = _to_numeric(df[src])
        else:
            df[dst] = np.nan

    # Guard 1: Basel III CET1 (IDT1CER) pre-2015 zero-sentinel masking.
    pre_basel3 = df["repdte"] < pd.Timestamp(BASEL_III_CET1_START)
    df.loc[pre_basel3 & (df["cet1_ratio"] == 0), "cet1_ratio"] = np.nan

    # Guard 2: CBLR election flag (2020Q1+). CBLR banks are exempt from risk-based ratios.
    df["cblr_elected_flag"] = (
        (df["repdte"] >= pd.Timestamp(CBLR_START)) & (df["cblr_ind_raw"] == 1)
    ).astype(np.int8)

    # Guard 2b (dataset v2, post-publication audit FDIC-F1): BankFind returns a literal 0.0 (not
    # null) in the risk-based capital ratios for CBLR-electing banks, which are exempt from
    # reporting them. Verified on the v1 panel: 47,348 of 47,348 CBLR-elected rows hold 0.0 in all
    # three fields. Convert exactly those rows to NaN. Zeros on non-electing banks are NOT touched:
    # they are not verified as non-reporting sentinels (see dataset card for the residual count).
    cblr_rows = df["cblr_elected_flag"] == 1
    for rbc_col in CBLR_NONREPORTING_RBC_COLUMNS:
        df.loc[cblr_rows & (df[rbc_col] == 0), rbc_col] = np.nan

    # Guard 3: DEPUNINS missingness — NEVER impute missing DEPUNINS as 0!
    df["depunins_missing_flag"] = df["depunins_k"].isna().astype(np.int8)
    df["uninsured_deposit_share"] = _safe_div(df["depunins_k"], df["dep_k"])
    df["cash_to_uninsured_dep"] = _safe_div(df["chbal_k"], df["depunins_k"])
    df["noncore_deposit_share"] = _safe_div(df["dep_k"] - df["coredep_k"], df["dep_k"])
    # A deposit share outside [0, 1] is a reporting error (146 of ~715k rows); keep it as NaN.
    for col in ("uninsured_deposit_share", "noncore_deposit_share"):
        df[col] = df[col].where(df[col].between(0.0, 1.0))

    # CAMELS balance-sheet ratios (all computed on consistent thousands-USD levels).
    df["log_asset"] = np.log1p(df["asset_k"].clip(lower=0))
    df["large_bank_flag"] = (df["asset_k"] >= LARGE_BANK_ASSET_THOUSANDS).astype(np.int8)
    df["equity_to_assets"] = _safe_div(df["eq_k"], df["asset_k"])
    df["loans_to_assets"] = _safe_div(df["lnlsnet_k"], df["asset_k"])
    df["securities_to_assets"] = _safe_div(df["sc_k"], df["asset_k"])
    df["cash_to_assets"] = _safe_div(df["chbal_k"], df["asset_k"])
    df["past_due_90_to_assets"] = _safe_div(df["p9asset_k"], df["asset_k"])
    df["nonaccrual_to_assets"] = _safe_div(df["naasset_k"], df["asset_k"])

    # Lagged growth rates strictly within each bank (checking exact 1Q / 4Q spacing).
    df = df.sort_values(["cert", "repdte"]).reset_index(drop=True)
    grp = df.groupby("cert", sort=False)
    prev_repdte = grp["repdte"].shift(1)
    prev4_repdte = grp["repdte"].shift(4)
    q1_gap = (df["repdte"] - prev_repdte).dt.days.between(80, 100)
    q4_gap = (df["repdte"] - prev4_repdte).dt.days.between(355, 375)

    prev_asset = grp["asset_k"].shift(1).where(q1_gap)
    prev4_dep = grp["dep_k"].shift(4).where(q4_gap)
    prev4_loan = grp["lnlsnet_k"].shift(4).where(q4_gap)

    df["qoq_asset_growth"] = _safe_div(df["asset_k"] - prev_asset, prev_asset).clip(-1.0, 5.0)
    df["yoy_deposit_growth"] = _safe_div(df["dep_k"] - prev4_dep, prev4_dep).clip(-1.0, 5.0)
    df["yoy_loan_growth"] = _safe_div(df["lnlsnet_k"] - prev4_loan, prev4_loan).clip(-1.0, 5.0)

    # Join bank-level failure date and active status.
    meta_cols = ["cert", "failure_date", "active_flag", "charter_class", "state"]
    if "assistance_date" in dim_bank.columns:
        meta_cols.append("assistance_date")
    bank_meta = dim_bank[meta_cols].copy()
    df = df.merge(bank_meta, on="cert", how="left")

    # Last observed Call Report date per bank (for competing-risk merger censoring).
    last_rep = df.groupby("cert")["repdte"].transform("max")
    df["bank_last_repdte"] = last_rep

    max_repdte = df["repdte"].max()
    if snapshot_date is None:
        max_fail = dim_bank["failure_date"].max()
        candidates = [d for d in (max_repdte + pd.Timedelta(days=lag_days), max_fail) if pd.notna(d)]
        snapshot_date = max(candidates)
    else:
        snapshot_date = pd.Timestamp(snapshot_date)

    # Strict +45-day Call Report publication lag.
    pub_date = df["repdte"] + pd.Timedelta(days=lag_days)
    df["public_available_date"] = pub_date
    df["year"] = df["repdte"].dt.year.astype(np.int32)
    df["quarter"] = df["repdte"].dt.quarter.astype(np.int8)

    fail_dt = df["failure_date"]
    assist_dt = df["assistance_date"] if "assistance_date" in df.columns else pd.Series(pd.NaT, index=df.index)
    # Already failed on or before public availability -> MUST NOT be scored as a live prediction origin!
    df["already_failed_by_pub_date"] = (fail_dt.notna() & (fail_dt <= pub_date)).astype(np.int8)

    # Horizon target construction with strict +45d lag, right-censoring, and competing-risk merger censoring.
    for label, h_days in (("4q", horizon_4q_days), ("8q", horizon_8q_days)):
        h_end = pub_date + pd.Timedelta(days=h_days)
        failed_in_h = fail_dt.notna() & (fail_dt > pub_date) & (fail_dt <= h_end)
        right_censored = h_end > snapshot_date
        # Competing risk: bank did NOT fail in horizon, snapshot is past h_end,
        # yet bank stopped filing Call Reports >120 days before h_end (voluntary merger/exit).
        # Specifically, if a bank survives past h_end, its bank_last_repdte must reach
        # at least the last quarter-end on or before h_end (within 135 days of h_end),
        # OR bank is still active at max_repdte.
        exited_nonfailure = (
            (~failed_in_h)
            & (~right_censored)
            & (df["already_failed_by_pub_date"] == 0)
            & (last_rep < (h_end - pd.Timedelta(days=135)))
            & (last_rep < max_repdte)
        )
        df[f"exited_merger_within_{label}"] = exited_nonfailure.astype(np.int8)
        df[f"right_censored_{label}"] = right_censored.astype(np.int8)
        # Open-bank assistance is not a failure; flagged so it can be reported separately.
        df[f"assisted_within_{label}"] = (
            assist_dt.notna() & (assist_dt > pub_date) & (assist_dt <= h_end)
        ).astype(np.int8)

        target = pd.Series(pd.NA, index=df.index, dtype="Int8")
        # Positive class: strictly after public_available_date and within horizon
        target[failed_in_h] = 1
        # Negative class: alive at pub_date, not failed in horizon, not right-censored, not exited via merger
        survived = (
            (df["already_failed_by_pub_date"] == 0)
            & (~failed_in_h)
            & (~right_censored)
            & (~exited_nonfailure)
        )
        target[survived] = 0
        df[f"fail_within_{label}"] = target

    # Compact, lossless typing for analytical panel (keeps raw/ + processed/ strictly <180 MB):
    # - Keep core balance-sheet dollar levels (asset_k, dep_k, depunins_k, eq_k) in float64
    #   (exact for multi-trillion banks in thousands USD); full raw dollar schedules remain in raw/.
    # - Store continuous ratios/growth rates in float32 (~7 significant digits) and low-card strings as category.
    ratio_float32_cols = [
        "log_asset", "equity_to_assets", "tier1_leverage_ratio", "tier1_rbc_ratio",
        "cet1_ratio", "total_rbc_ratio",
        "noncurrent_loans_ratio", "past_due_90_to_assets", "nonaccrual_to_assets",
        "loans_to_assets", "securities_to_assets", "cash_to_assets",
        "roa", "roe", "nim", "efficiency_ratio",
        "uninsured_deposit_share", "noncore_deposit_share", "cash_to_uninsured_dep",
        "qoq_asset_growth", "yoy_deposit_growth", "yoy_loan_growth",
    ]
    for col in ratio_float32_cols:
        df[col] = df[col].astype(np.float32)
    for cat_col in ("charter_class", "state"):
        df[cat_col] = df[cat_col].astype("category")

    keep_cols = [
        "cert", "repdte", "year", "quarter", "public_available_date",
        "charter_class", "state", "large_bank_flag",
        "asset_k", "dep_k", "depunins_k", "eq_k",
        *ratio_float32_cols,
        "cblr_elected_flag", "depunins_missing_flag",
        "failure_date", "bank_last_repdte", "already_failed_by_pub_date",
        "exited_merger_within_4q", "right_censored_4q", "assisted_within_4q", "fail_within_4q",
        "exited_merger_within_8q", "right_censored_8q", "assisted_within_8q", "fail_within_8q",
    ]
    return df[keep_cols].reset_index(drop=True)


def build_and_save_panel(
    data_dir: Path,
    manifest_out: Path,
    pull_if_missing: bool = True,
    start_year: int = 2001,
    end_year: int = 2026,
) -> Dict[str, Any]:
    """Pull raw FDIC data (if needed), build Parquet panel, and write compact Git-safe manifest."""
    data_dir = Path(data_dir)
    if pull_if_missing:
        client = FDICClient()
        pull_info = client.pull_all_to_dir(data_dir, start_year=start_year, end_year=end_year)
    else:
        pull_info = {"raw_dir": str(data_dir / "raw"), "total_bytes": directory_size_bytes(data_dir)}
        # Rebuilding from cached raw files: keep the row counts recorded at pull time.
        prev = Path(manifest_out)
        if prev.exists():
            prev_rows = json.loads(prev.read_text(encoding="utf-8")).get("pull_summary", {})
            pull_info["yearly_financial_rows"] = prev_rows.get("yearly_financial_rows", {})

    raw_dir = data_dir / "raw"
    inst_df = pd.read_parquet(raw_dir / "institutions.parquet")
    fail_df = pd.read_parquet(raw_dir / "failures.parquet")
    fin_files = sorted((raw_dir / "financials_by_year").glob("financials_*.parquet"))
    if not fin_files:
        raise FileNotFoundError(f"No yearly financials Parquet files found in {raw_dir}")
    fin_df = pd.concat([pd.read_parquet(p) for p in fin_files], ignore_index=True)

    dim_bank = build_dim_bank(inst_df, fail_df, panel_start=f"{start_year}-01-01")
    fact_bq = build_fact_bank_quarter(fin_df, dim_bank)

    proc_dir = data_dir / "processed"
    proc_dir.mkdir(parents=True, exist_ok=True)
    dim_path = proc_dir / "dim_bank.parquet"
    fact_path = proc_dir / "fact_bank_quarter.parquet"
    dim_bank.to_parquet(dim_path, index=False, compression="zstd", compression_level=9)
    fact_bq.to_parquet(fact_path, index=False, compression="zstd", compression_level=9)

    total_bytes = directory_size_bytes(data_dir)
    if total_bytes > MAX_LOCAL_BYTES:
        raise RuntimeError(f"Total FDIC data directory {total_bytes} B exceeded {MAX_LOCAL_BYTES} B cap!")

    # Compute missingness audit for DEPUNINS & Tier 1 capital by size tier and era.
    dep_miss_small = float(fact_bq.loc[fact_bq["large_bank_flag"] == 0, "depunins_missing_flag"].mean())
    dep_miss_large = float(fact_bq.loc[fact_bq["large_bank_flag"] == 1, "depunins_missing_flag"].mean())
    dep_miss_2023_small = float(
        fact_bq.loc[(fact_bq["year"] >= 2023) & (fact_bq["large_bank_flag"] == 0), "depunins_missing_flag"].mean()
    )
    dep_miss_2023_large = float(
        fact_bq.loc[(fact_bq["year"] >= 2023) & (fact_bq["large_bank_flag"] == 1), "depunins_missing_flag"].mean()
    )

    fail_by_year = (
        dim_bank.loc[dim_bank["failure_date"].notna() & (dim_bank["failure_date"].dt.year >= start_year)]
        .groupby(dim_bank["failure_date"].dt.year)
        .size()
        .to_dict()
    )
    fail_by_year = {int(k): int(v) for k, v in sorted(fail_by_year.items())}

    manifest: Dict[str, Any] = {
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "FDIC BankFind Suite API (https://banks.data.fdic.gov/api)",
        "licence": "FDIC public data (see LICENSE_AND_ATTRIBUTION.md); Call Report figures are filed by banks, not a 17 U.S.C. 105 work",
        "publication_lag_days": PUBLICATION_LAG_DAYS,
        "local_data_total_bytes": total_bytes,
        "local_data_total_mb": round(total_bytes / (1024 * 1024), 2),
        "storage_cap_mb": round(MAX_LOCAL_BYTES / (1024 * 1024), 2),
        "artifacts": {
            "dim_bank.parquet": {"rows": int(len(dim_bank)), "bytes": dim_path.stat().st_size, "sha256": sha256_file(dim_path)},
            "fact_bank_quarter.parquet": {"rows": int(len(fact_bq)), "bytes": fact_path.stat().st_size, "sha256": sha256_file(fact_path)},
        },
        "panel_coverage": {
            "min_repdte": str(fact_bq["repdte"].min().date()),
            "max_repdte": str(fact_bq["repdte"].max().date()),
            "distinct_certs_in_panel": int(fact_bq["cert"].nunique()),
            "failures_in_window_2001_plus": int(sum(fail_by_year.values())),
            "failures_by_year": fail_by_year,
            "assistance_events_in_window": int(
                (dim_bank["assistance_date"].dt.year >= start_year).sum()
            ),
            "rows_assisted_within_4q": int((fact_bq["assisted_within_4q"] == 1).sum()),
            "rows_fail_within_4q_pos": int((fact_bq["fail_within_4q"] == 1).sum()),
            "rows_fail_within_4q_neg": int((fact_bq["fail_within_4q"] == 0).sum()),
            "rows_fail_within_4q_null_total": int(fact_bq["fail_within_4q"].isna().sum()),
            "rows_exited_merger_within_4q": int((fact_bq["exited_merger_within_4q"] == 1).sum()),
            "rows_already_failed_by_pub_date": int((fact_bq["already_failed_by_pub_date"] == 1).sum()),
            "rows_right_censored_4q": int((fact_bq["right_censored_4q"] == 1).sum()),
        },
        "missingness_audit": {
            "depunins_missing_rate_small_lt_1b": round(dep_miss_small, 4),
            "depunins_missing_rate_large_ge_1b": round(dep_miss_large, 4),
            "depunins_missing_rate_2023plus_small_lt_1b": round(dep_miss_2023_small, 4),
            "depunins_missing_rate_2023plus_large_ge_1b": round(dep_miss_2023_large, 4),
            "cblr_elected_rows_2020plus": int(fact_bq.loc[fact_bq["year"] >= 2020, "cblr_elected_flag"].sum()),
            "cblr_rbc_masked_to_nan_rows": {
                c: int((fact_bq["cblr_elected_flag"].eq(1) & fact_bq[c].isna()).sum())
                for c in CBLR_NONREPORTING_RBC_COLUMNS
            },
            "cblr_rbc_zero_remaining_rows": {
                c: int((fact_bq["cblr_elected_flag"].eq(1) & fact_bq[c].eq(0)).sum())
                for c in CBLR_NONREPORTING_RBC_COLUMNS
            },
            "noncblr_rbc_zero_rows_left_unchanged": {
                c: int((fact_bq["cblr_elected_flag"].eq(0) & fact_bq[c].eq(0)).sum())
                for c in CBLR_NONREPORTING_RBC_COLUMNS
            },
            "cet1_pre2015_nonnull_count": int(
                fact_bq.loc[fact_bq["repdte"] < pd.Timestamp(BASEL_III_CET1_START), "cet1_ratio"].notna().sum()
            ),
        },
        "pull_summary": {"yearly_financial_rows": pull_info.get("yearly_financial_rows", {})},
    }

    manifest_out = Path(manifest_out)
    manifest_out.parent.mkdir(parents=True, exist_ok=True)
    manifest_out.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    home_data = Path.home() / "KaggleData" / "finance" / "opp08_fdic"
    manifest_path = Path(__file__).resolve().parent / "artifacts" / "data_manifest.json"
    info = build_and_save_panel(home_data, manifest_path, pull_if_missing=True)
    print(json.dumps({
        "local_data_total_mb": info["local_data_total_mb"],
        "panel_coverage": info["panel_coverage"],
        "missingness_audit": info["missingness_audit"],
    }, indent=2))

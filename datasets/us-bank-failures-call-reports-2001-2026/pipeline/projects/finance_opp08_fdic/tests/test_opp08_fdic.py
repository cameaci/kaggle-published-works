"""Unit tests for OPP-08 FDIC Bank Failure Panel: lag boundary, DEPUNINS, censoring, leakage."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from projects.finance_opp08_fdic.build_panel import build_dim_bank, build_fact_bank_quarter
from projects.finance_opp08_fdic.modeling_eval import evaluate_regime
from projects.finance_opp08_fdic.schema import CAMELS_MODEL_FEATURES


def _make_synthetic_fdic():
    inst = pd.DataFrame([
        {"CERT": 101, "NAME": "Day44 Failed Bank", "ACTIVE": 0, "BKCLASS": "NM", "STALP": "CA", "ESTYMD": "01/01/1990", "INACTIVE": 1, "DATEUPDT": "05/20/2023"},
        {"CERT": 102, "NAME": "Day46 Failed Bank", "ACTIVE": 0, "BKCLASS": "NM", "STALP": "CA", "ESTYMD": "01/01/1990", "INACTIVE": 1, "DATEUPDT": "05/20/2023"},
        {"CERT": 103, "NAME": "Merged Bank", "ACTIVE": 0, "BKCLASS": "N", "STALP": "NY", "ESTYMD": "01/01/1990", "INACTIVE": 1, "DATEUPDT": "09/01/2023"},
        {"CERT": 104, "NAME": "Healthy Small Bank", "ACTIVE": 1, "BKCLASS": "SM", "STALP": "TX", "ESTYMD": "01/01/1990", "INACTIVE": 0, "DATEUPDT": "01/01/2026"},
    ])
    # REPDTE = 2023-03-31 -> +44 days = 2023-05-14; +45 days = 2023-05-15; +46 days = 2023-05-16.
    fail = pd.DataFrame([
        {"CERT": 101, "NAME": "Day44 Failed Bank", "FAILDATE": "05/14/2023", "SAVR": "DIF", "RESTYPE": "FAILURE", "COST": 1000, "QBFASSET": 500000, "QBFDEP": 400000, "CITYST": "LA, CA"},
        {"CERT": 102, "NAME": "Day46 Failed Bank", "FAILDATE": "05/16/2023", "SAVR": "DIF", "RESTYPE": "FAILURE", "COST": 2000, "QBFASSET": 1500000, "QBFDEP": 1200000, "CITYST": "SF, CA"},
    ])
    fin_rows = [
        # CERT 101: fails on day +44 -> MUST be excluded from 2023Q1 origin (already_failed_by_pub_date=1, fail_within_4q=NA)
        {"CERT": 101, "REPDTE": "20230331", "ASSET": 500000, "DEP": 400000, "DEPINS": 350000, "DEPUNINS": None, "COREDEP": 360000, "EQ": 40000, "LNLSNET": 300000, "SC": 100000, "CHBAL": 50000, "NAASSET": 5000, "P9ASSET": 1000, "P3ASSET": 2000, "RBC1AAJ": 7.5, "IDT1RWAJR": 9.0, "IDT1CER": 9.0, "RBCRWAJ": 10.0, "CBLRIND": 0, "NCLNLSR": 1.2, "EQV": 8.0, "ROA": 0.4, "ROE": 5.0, "NIMY": 3.0, "EEFFR": 70.0, "NETINC": 500},
        # CERT 102: fails on day +46 -> MUST be positive (already_failed_by_pub_date=0, fail_within_4q=1)
        {"CERT": 102, "REPDTE": "20230331", "ASSET": 1500000, "DEP": 1200000, "DEPINS": 200000, "DEPUNINS": 1000000, "COREDEP": 500000, "EQ": 100000, "LNLSNET": 700000, "SC": 600000, "CHBAL": 100000, "NAASSET": 1000, "P9ASSET": 500, "P3ASSET": 500, "RBC1AAJ": 6.8, "IDT1RWAJR": 11.0, "IDT1CER": 11.0, "RBCRWAJ": 12.0, "CBLRIND": 0, "NCLNLSR": 0.2, "EQV": 6.7, "ROA": 0.9, "ROE": 12.0, "NIMY": 2.4, "EEFFR": 60.0, "NETINC": 3000},
        # CERT 103: stops filing after 2023Q1 without failure (voluntary merger) -> competing-risk censored (fail_within_4q=NA)
        {"CERT": 103, "REPDTE": "20230331", "ASSET": 800000, "DEP": 650000, "DEPINS": 500000, "DEPUNINS": None, "COREDEP": 550000, "EQ": 80000, "LNLSNET": 500000, "SC": 200000, "CHBAL": 60000, "NAASSET": 1000, "P9ASSET": 200, "P3ASSET": 300, "RBC1AAJ": 9.5, "IDT1RWAJR": None, "IDT1CER": None, "RBCRWAJ": None, "CBLRIND": 1, "NCLNLSR": 0.3, "EQV": 10.0, "ROA": 1.1, "ROE": 11.0, "NIMY": 3.5, "EEFFR": 62.0, "NETINC": 2200},
        # CERT 104: healthy bank filing through 2025Q4 (also has 2008 row to test pre-Basel III IDT1CER=0 masking)
        {"CERT": 104, "REPDTE": "20080331", "ASSET": 250000, "DEP": 200000, "DEPINS": 180000, "DEPUNINS": None, "COREDEP": 185000, "EQ": 25000, "LNLSNET": 150000, "SC": 50000, "CHBAL": 25000, "NAASSET": 500, "P9ASSET": 100, "P3ASSET": 100, "RBC1AAJ": 10.0, "IDT1RWAJR": 12.0, "IDT1CER": 0.0, "RBCRWAJ": 13.0, "CBLRIND": None, "NCLNLSR": 0.4, "EQV": 10.0, "ROA": 1.0, "ROE": 10.0, "NIMY": 3.8, "EEFFR": 58.0, "NETINC": 600},
        {"CERT": 104, "REPDTE": "20230331", "ASSET": 300000, "DEP": 240000, "DEPINS": 210000, "DEPUNINS": None, "COREDEP": 220000, "EQ": 32000, "LNLSNET": 180000, "SC": 60000, "CHBAL": 30000, "NAASSET": 500, "P9ASSET": 100, "P3ASSET": 100, "RBC1AAJ": 10.5, "IDT1RWAJR": 13.0, "IDT1CER": 13.0, "RBCRWAJ": 14.0, "CBLRIND": 0, "NCLNLSR": 0.3, "EQV": 10.6, "ROA": 1.2, "ROE": 11.2, "NIMY": 3.6, "EEFFR": 57.0, "NETINC": 900},
        {"CERT": 104, "REPDTE": "20241231", "ASSET": 310000, "DEP": 245000, "DEPINS": 215000, "DEPUNINS": None, "COREDEP": 225000, "EQ": 34000, "LNLSNET": 185000, "SC": 62000, "CHBAL": 32000, "NAASSET": 500, "P9ASSET": 100, "P3ASSET": 100, "RBC1AAJ": 10.8, "IDT1RWAJR": 13.2, "IDT1CER": 13.2, "RBCRWAJ": 14.2, "CBLRIND": 0, "NCLNLSR": 0.3, "EQV": 10.9, "ROA": 1.2, "ROE": 11.0, "NIMY": 3.6, "EEFFR": 56.0, "NETINC": 920},
        {"CERT": 104, "REPDTE": "20251231", "ASSET": 320000, "DEP": 250000, "DEPINS": 220000, "DEPUNINS": None, "COREDEP": 230000, "EQ": 36000, "LNLSNET": 190000, "SC": 65000, "CHBAL": 35000, "NAASSET": 500, "P9ASSET": 100, "P3ASSET": 100, "RBC1AAJ": 11.0, "IDT1RWAJR": 13.5, "IDT1CER": 13.5, "RBCRWAJ": 14.5, "CBLRIND": 0, "NCLNLSR": 0.3, "EQV": 11.2, "ROA": 1.25, "ROE": 11.1, "NIMY": 3.6, "EEFFR": 55.0, "NETINC": 950},
    ]
    return inst, fail, pd.DataFrame(fin_rows)


def test_day44_vs_day46_publication_lag_boundary():
    inst, fail, fin = _make_synthetic_fdic()
    dim = build_dim_bank(inst, fail)
    fact = build_fact_bank_quarter(fin, dim, snapshot_date=pd.Timestamp("2026-06-30"))

    r101 = fact[(fact["cert"] == 101) & (fact["repdte"] == "2023-03-31")].iloc[0]
    r102 = fact[(fact["cert"] == 102) & (fact["repdte"] == "2023-03-31")].iloc[0]

    # Day +44 failure happened BEFORE public_available_date (day +45): MUST NOT be a training/test positive!
    assert r101["already_failed_by_pub_date"] == 1
    assert pd.isna(r101["fail_within_4q"])
    assert pd.isna(r101["fail_within_8q"])

    # Day +46 failure happened strictly AFTER public_available_date (day +45): MUST be positive!
    assert r102["already_failed_by_pub_date"] == 0
    assert r102["fail_within_4q"] == 1
    assert r102["fail_within_8q"] == 1


def test_depunins_missingness_never_imputed_to_zero_and_basel3_cblr_guards():
    inst, fail, fin = _make_synthetic_fdic()
    dim = build_dim_bank(inst, fail)
    fact = build_fact_bank_quarter(fin, dim, snapshot_date=pd.Timestamp("2026-06-30"))

    r104_2008 = fact[(fact["cert"] == 104) & (fact["repdte"] == "2008-03-31")].iloc[0]
    r104_2023 = fact[(fact["cert"] == 104) & (fact["repdte"] == "2023-03-31")].iloc[0]
    r103_2023 = fact[(fact["cert"] == 103) & (fact["repdte"] == "2023-03-31")].iloc[0]
    r102_2023 = fact[(fact["cert"] == 102) & (fact["repdte"] == "2023-03-31")].iloc[0]

    # Missing DEPUNINS must remain NaN with missing flag = 1 (NEVER 0!)
    assert r104_2023["depunins_missing_flag"] == 1
    assert pd.isna(r104_2023["depunins_k"])
    assert pd.isna(r104_2023["uninsured_deposit_share"])

    # Reported DEPUNINS computes exact ratio
    assert r102_2023["depunins_missing_flag"] == 0
    assert r102_2023["uninsured_deposit_share"] == pytest.approx(1_000_000 / 1_200_000)

    # Pre-2015 Basel III IDT1CER = 0 sentinel must be masked to NaN
    assert pd.isna(r104_2008["cet1_ratio"])
    assert r104_2023["cet1_ratio"] == pytest.approx(13.0)

    # CBLR flag preserved for 2020+ electing community bank
    assert r103_2023["cblr_elected_flag"] == 1
    assert pd.isna(r103_2023["tier1_rbc_ratio"])


def test_cblr_zero_sentinels_become_nan_but_other_zeros_and_values_are_kept():
    """FDIC-F1: BankFind returns literal 0.0 (not null) for CBLR banks' risk-based ratios."""
    inst, fail, fin = _make_synthetic_fdic()
    fin = fin.copy()
    fin["IDT1RWAJR"] = fin["IDT1RWAJR"].astype(object)
    fin["IDT1CER"] = fin["IDT1CER"].astype(object)
    fin["RBCRWAJ"] = fin["RBCRWAJ"].astype(object)
    sel = (fin["CERT"] == 103) & (fin["REPDTE"] == "20230331")
    for col in ("IDT1RWAJR", "IDT1CER", "RBCRWAJ"):
        fin.loc[sel, col] = 0.0                      # realistic BankFind CBLR payload
    # Non-CBLR bank with a genuinely reported zero tier-1 RBC ratio: must be preserved.
    sel2 = (fin["CERT"] == 102) & (fin["REPDTE"] == "20230331")
    fin.loc[sel2, "IDT1RWAJR"] = 0.0
    # CBLR bank that actually reports a non-zero ratio: must be preserved.
    sel3 = (fin["CERT"] == 104) & (fin["REPDTE"] == "20241231")
    fin.loc[sel3, "CBLRIND"] = 1
    dim = build_dim_bank(inst, fail)
    fact = build_fact_bank_quarter(fin, dim, snapshot_date=pd.Timestamp("2026-06-30"))

    r103 = fact[(fact["cert"] == 103) & (fact["repdte"] == "2023-03-31")].iloc[0]
    assert r103["cblr_elected_flag"] == 1
    for col in ("tier1_rbc_ratio", "cet1_ratio", "total_rbc_ratio"):
        assert pd.isna(r103[col]), col
    assert r103["tier1_leverage_ratio"] == pytest.approx(9.5)

    r102 = fact[(fact["cert"] == 102) & (fact["repdte"] == "2023-03-31")].iloc[0]
    assert r102["cblr_elected_flag"] == 0
    assert r102["tier1_rbc_ratio"] == 0.0

    r104 = fact[(fact["cert"] == 104) & (fact["repdte"] == "2024-12-31")].iloc[0]
    assert r104["cblr_elected_flag"] == 1
    assert r104["tier1_rbc_ratio"] == pytest.approx(13.2, rel=1e-5)


def test_competing_risk_merger_censoring_and_right_censoring():
    inst, fail, fin = _make_synthetic_fdic()
    dim = build_dim_bank(inst, fail)
    fact = build_fact_bank_quarter(fin, dim, snapshot_date=pd.Timestamp("2026-06-30"))

    # CERT 103 stopped filing after 2023-03-31 without failing -> merger censored, NOT fail_within_4q=0!
    r103 = fact[(fact["cert"] == 103) & (fact["repdte"] == "2023-03-31")].iloc[0]
    assert r103["exited_merger_within_4q"] == 1
    assert pd.isna(r103["fail_within_4q"])

    # CERT 104 2023-03-31 survived through 2025-12-31 -> fail_within_4q = 0
    r104_2023 = fact[(fact["cert"] == 104) & (fact["repdte"] == "2023-03-31")].iloc[0]
    assert r104_2023["exited_merger_within_4q"] == 0
    assert r104_2023["right_censored_4q"] == 0
    assert r104_2023["fail_within_4q"] == 0

    # CERT 104 2025-12-31 horizon ends 2027-02-14 > 2026-06-30 -> right censored (NA)
    r104_2025 = fact[(fact["cert"] == 104) & (fact["repdte"] == "2025-12-31")].iloc[0]
    assert r104_2025["right_censored_4q"] == 1
    assert pd.isna(r104_2025["fail_within_4q"])


def test_regime_eval_enforces_strict_temporal_cutoff():
    rng = np.random.default_rng(7)
    rows = []
    for yr in (2004, 2005, 2006, 2008, 2009):
        for i in range(60):
            risk = rng.normal(0, 1)
            y = int(risk > 1.3)
            row = {f: float(rng.normal(0, 1)) for f in CAMELS_MODEL_FEATURES}
            row["noncurrent_loans_ratio"] = 4.0 * y + float(rng.normal(0, 0.5))
            row["depunins_missing_flag"] = 0
            row["cblr_elected_flag"] = 0
            row["cert"] = yr * 1000 + i
            row["repdte"] = pd.Timestamp(f"{yr}-03-31")
            row["year"] = yr
            row["public_available_date"] = row["repdte"] + pd.Timedelta(days=45)
            row["large_bank_flag"] = int(i % 2 == 0)
            row["fail_within_4q"] = y
            rows.append(row)
    df = pd.DataFrame(rows)
    res = evaluate_regime(
        df,
        regime_name="synthetic_regime",
        train_outcome_cutoff="2007-12-31",
        inner_cal_start_year=2006,
        test_start="2008-03-31",
        test_end="2009-12-31",
    )
    assert res["train_rows"] == 180
    assert res["test_rows"] == 120
    assert res["models"]["camels_logit"]["raw"]["roc_auc"] > 0.9
    assert res["models"]["regularized_lgbm"]["raw"]["roc_auc"] > 0.9


def _assistance_case():
    inst = pd.DataFrame([
        {"CERT": c, "NAME": n, "ACTIVE": a, "BKCLASS": "NM", "STALP": "TX", "ESTYMD": "01/01/1980",
         "INACTIVE": 1 - a, "DATEUPDT": "01/01/2026"}
        for c, n, a in ((201, "Assisted Only", 1), (202, "Old Assist Then Fail", 0), (203, "Fail Then Fail", 0))
    ])
    fail = pd.DataFrame([
        # Open-bank assistance only: must never become a failure.
        {"CERT": 201, "FAILDATE": "6/15/2009", "RESTYPE": "ASSISTANCE", "COST": 0, "QBFASSET": 1, "QBFDEP": 1},
        # 1988 assistance then a 2010 closure: the 2010 closure is the failure.
        {"CERT": 202, "FAILDATE": "2/12/1988", "RESTYPE": "ASSISTANCE", "COST": 0, "QBFASSET": 1, "QBFDEP": 1},
        {"CERT": 202, "FAILDATE": "3/19/2010", "RESTYPE": "FAILURE", "COST": 9, "QBFASSET": 1, "QBFDEP": 1},
        # Two closures (pre-window and in-window): in-window one wins.
        {"CERT": 203, "FAILDATE": "1/10/1991", "RESTYPE": "FAILURE", "COST": 1, "QBFASSET": 1, "QBFDEP": 1},
        {"CERT": 203, "FAILDATE": "8/01/2009", "RESTYPE": "FAILURE", "COST": 2, "QBFASSET": 1, "QBFDEP": 1},
    ])
    base = {"ASSET": 400000, "DEP": 300000, "DEPINS": 250000, "DEPUNINS": None, "COREDEP": 260000,
            "EQ": 30000, "LNLSNET": 250000, "SC": 80000, "CHBAL": 20000, "NAASSET": 900, "P9ASSET": 300,
            "P3ASSET": 200, "RBC1AAJ": 8.0, "IDT1RWAJR": 10.0, "IDT1CER": 0.0, "RBCRWAJ": 11.0, "CBLRIND": None,
            "NCLNLSR": 2.0, "EQV": 7.5, "ROA": 0.1, "ROE": 1.0, "NIMY": 3.0, "EEFFR": 80.0, "NETINC": 50}
    fin = pd.DataFrame([
        {**base, "CERT": c, "REPDTE": d}
        for c in (201, 202, 203)
        for d in ("20080930", "20081231", "20090331", "20090630", "20090930", "20091231")
    ])
    return inst, fail, fin


def test_assistance_is_not_a_failure_and_later_failure_is_kept():
    inst, fail, fin = _assistance_case()
    dim = build_dim_bank(inst, fail).set_index("cert")

    assert not dim.loc[201, "failed_ever"]
    assert dim.loc[201, "assisted_ever"]
    assert dim.loc[202, "failure_date"] == pd.Timestamp("2010-03-19")
    assert dim.loc[203, "failure_date"] == pd.Timestamp("2009-08-01")

    fact = build_fact_bank_quarter(fin, dim.reset_index(), snapshot_date=pd.Timestamp("2026-06-30"))
    r201 = fact[(fact["cert"] == 201) & (fact["repdte"] == "2008-12-31")].iloc[0]
    assert r201["assisted_within_4q"] == 1
    assert r201["fail_within_4q"] != 1

    # Before the fix CERT 202 kept the 1988 date, so every row looked already-failed.
    r202 = fact[(fact["cert"] == 202) & (fact["repdte"] == "2009-06-30")].iloc[0]
    assert r202["already_failed_by_pub_date"] == 0
    assert r202["fail_within_4q"] == 1


def test_unknown_resolution_type_is_rejected():
    inst, fail, _ = _assistance_case()
    fail.loc[0, "RESTYPE"] = "SOMETHING_NEW"
    with pytest.raises(ValueError, match="RESTYPE"):
        build_dim_bank(inst, fail)


def test_unknown_type_with_missing_date_is_still_rejected():
    inst, fail, _ = _assistance_case()
    fail.loc[0, ["RESTYPE", "FAILDATE"]] = ["SOMETHING_NEW", None]
    with pytest.raises(ValueError, match="RESTYPE"):
        build_dim_bank(inst, fail)


def test_assistance_only_bank_missing_from_institutions_is_kept():
    inst, fail, _ = _assistance_case()
    dim = build_dim_bank(inst[inst["CERT"] != 201], fail).set_index("cert")
    assert dim.loc[201, "assisted_ever"]
    assert not dim.loc[201, "failed_ever"]


def test_right_censored_rows_are_left_out_of_the_test_cohort():
    df = _synthetic_regime_df()
    # Observed failures whose horizon runs past the snapshot: label 1 but censored.
    cens = df.index[(df["year"] == 2009) & (df["fail_within_4q"] == 1)][:3]
    df.loc[cens, "right_censored_4q"] = 1
    res = evaluate_regime(df, "synthetic", train_outcome_cutoff="2007-12-31", inner_cal_start_year=2005,
                          test_start="2008-03-31", test_end="2009-12-31", n_boot=0)
    expected = df[df.repdte.between("2008-03-31", "2009-12-31") & df.right_censored_4q.eq(0)]
    assert res["test_rows"] == len(expected)


def _synthetic_regime_df(seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for yr in (2003, 2004, 2005, 2006, 2008, 2009):
        for i in range(80):
            y = int(rng.normal() > 1.3)
            row = {f: float(rng.normal()) for f in CAMELS_MODEL_FEATURES}
            row["noncurrent_loans_ratio"] = 4.0 * y + float(rng.normal(0, 0.5))
            row.update(depunins_missing_flag=0, cblr_elected_flag=0, cert=i, year=yr,
                       repdte=pd.Timestamp(f"{yr}-03-31"), large_bank_flag=int(i % 2 == 0),
                       fail_within_4q=y, exited_merger_within_4q=0, right_censored_4q=0,
                       already_failed_by_pub_date=0)
            row["public_available_date"] = row["repdte"] + pd.Timedelta(days=45)
            rows.append(row)
    df = pd.DataFrame(rows)
    df["fail_within_4q"] = df["fail_within_4q"].astype("Int8")
    return df


def test_leaky_training_window_raises():
    df = _synthetic_regime_df()
    # Test starts before the training outcome cutoff -> overlapping windows must be refused.
    with pytest.raises(AssertionError, match="Temporal leakage"):
        evaluate_regime(df, "leaky", train_outcome_cutoff="2007-12-31", inner_cal_start_year=2005,
                        test_start="2006-03-31", test_end="2009-12-31", n_boot=0)


def test_bootstrap_cis_and_exit_sensitivity_are_reported():
    df = _synthetic_regime_df()
    # Turn a few test rows into merger exits (NULL target, exit flag set).
    exits = df.index[(df["year"] == 2009) & (df["fail_within_4q"] == 0)][:5]
    df.loc[exits, "fail_within_4q"] = pd.NA
    df.loc[exits, "exited_merger_within_4q"] = 1

    res = evaluate_regime(df, "synthetic", train_outcome_cutoff="2007-12-31", inner_cal_start_year=2005,
                          test_start="2008-03-31", test_end="2009-12-31", n_boot=200)
    raw = res["models"]["camels_logit"]["raw"]
    assert raw["n_failed_banks"] == res["test_distinct_failed_banks"]

    boot = res["bank_cluster_bootstrap"]["all"]
    lo, hi = boot["camels_logit"]["roc_auc_ci95"]
    assert lo <= raw["roc_auc"] <= hi
    assert boot["regularized_lgbm_minus_camels_logit"]["roc_auc_ci95"] is not None

    sens = res["models"]["camels_logit"]["merger_exit_sensitivity"]
    assert sens["n_exit_rows"] == 5
    assert sens["exits_as_negatives"]["n_rows"] == res["test_rows"] + 5


def test_deposit_shares_outside_unit_interval_become_nan():
    inst, fail, fin = _make_synthetic_fdic()
    fin.loc[fin["CERT"] == 102, "DEPUNINS"] = 1_500_000  # more uninsured than total deposits
    fact = build_fact_bank_quarter(fin, build_dim_bank(inst, fail), snapshot_date=pd.Timestamp("2026-06-30"))
    r102 = fact[fact["cert"] == 102].iloc[0]
    assert pd.isna(r102["uninsured_deposit_share"])
    assert r102["depunins_missing_flag"] == 0  # the raw value was reported, just implausible


def test_unknown_type_without_cert_is_still_rejected():
    inst, fail, _ = _assistance_case()
    fail.loc[0, ["RESTYPE", "CERT"]] = ["SOMETHING_NEW", None]
    with pytest.raises(ValueError, match="RESTYPE"):
        build_dim_bank(inst, fail)


def test_two_year_target_uses_a_two_year_embargo():
    df = _synthetic_regime_df()
    df["fail_within_8q"] = df["fail_within_4q"]
    df["right_censored_8q"] = 0
    res = evaluate_regime(df, "8q", train_outcome_cutoff="2007-12-31", inner_cal_start_year=2004,
                          test_start="2008-03-31", test_end="2009-12-31", target_col="fail_within_8q", n_boot=0)
    # Two-year labels must have matured by the cutoff: 2006 reports (+45d +730d) have not.
    settled = (df.public_available_date + pd.Timedelta(days=730)) <= pd.Timestamp("2007-12-31")
    assert res["train_rows"] == int(settled.sum())
    assert res["train_rows"] < int((df.year <= 2006).sum())

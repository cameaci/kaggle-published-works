"""Strictly out-of-time 2008 GFC vs 2023 Regional Bank Crisis regime-shift evaluation.

Compares interpretable CAMELS discrete-time L2 Logistic Regression vs regularized
LightGBM across strict temporal splits with zero look-ahead:
  - Regime 1 (2008 GFC): Train pub_date <= 2007-12-31 (horizon fully realized by
    2007-12-31 -> train repdte <= 2006-09-30!) -> Test repdte in 2008..2010.
  - Regime 2 (2023 Regional Bank Crisis): Train horizon fully realized by
    2022-12-31 (repdte <= 2021-09-30) -> Test repdte in 2022Q4..2025Q4 (capturing
    all 2023-2026 failures with +45d lag).
  - Calibration (Platt sigmoid & piecewise-linear isotonic) is fitted strictly on
    an inner temporal holdout inside the training window (NEVER on test labels!).
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from .schema import CAMELS_MODEL_FEATURES, HORIZON_4Q_DAYS, HORIZON_8Q_DAYS, PUBLICATION_LAG_DAYS


def recall_at_top_frac(y_true: np.ndarray, y_score: np.ndarray, frac: float) -> float:
    n_pos = int(np.sum(y_true == 1))
    if n_pos == 0 or len(y_true) == 0:
        return float("nan")
    k = max(1, int(np.ceil(len(y_true) * frac)))
    order = np.argsort(-y_score, kind="mergesort")[:k]
    return float(np.sum(y_true[order] == 1) / n_pos)


MIN_FAILED_BANKS_FOR_CLAIM = 10
N_BOOTSTRAP = 1000


def compute_metrics(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    certs: Optional[np.ndarray] = None,
) -> Dict[str, Optional[float]]:
    y_true = np.asarray(y_true, dtype=int)
    y_prob = np.clip(np.asarray(y_prob, dtype=float), 1e-7, 1.0 - 1e-7)
    n_pos = int(y_true.sum())
    n_tot = int(len(y_true))
    out: Dict[str, Optional[float]] = {
        "n_rows": n_tot,
        "n_positives": n_pos,
        "n_failed_banks": int(len(np.unique(certs[y_true == 1]))) if certs is not None else None,
        "base_rate": round(n_pos / n_tot, 6) if n_tot else None,
        "brier": round(float(brier_score_loss(y_true, y_prob)), 6) if n_tot else None,
        "log_loss": round(float(log_loss(y_true, y_prob, labels=[0, 1])), 6) if n_tot else None,
    }
    if n_pos > 0 and n_pos < n_tot:
        out["roc_auc"] = round(float(roc_auc_score(y_true, y_prob)), 6)
        out["pr_auc"] = round(float(average_precision_score(y_true, y_prob)), 6)
        out["recall_top_1pct"] = round(recall_at_top_frac(y_true, y_prob, 0.01), 6)
        out["recall_top_5pct"] = round(recall_at_top_frac(y_true, y_prob, 0.05), 6)
    else:
        out["roc_auc"] = None
        out["pr_auc"] = None
        out["recall_top_1pct"] = None
        out["recall_top_5pct"] = None
    if certs is not None:
        out["small_sample"] = bool(out["n_failed_banks"] < MIN_FAILED_BANKS_FOR_CLAIM)
    return out


def bank_cluster_bootstrap(
    y_true: np.ndarray,
    scores: Dict[str, np.ndarray],
    certs: np.ndarray,
    n_boot: int = N_BOOTSTRAP,
    seed: int = 2026,
    diff_pair: Optional[Tuple[str, str]] = None,
) -> Dict[str, Any]:
    """95% percentile CIs for ROC-AUC and PR-AUC, resampling banks rather than rows.

    Each replicate draws CERTs with replacement; a bank drawn k times enters with
    weight k on all of its quarters. That keeps the within-bank correlation the
    row-level bootstrap would ignore.
    """
    y_true = np.asarray(y_true, dtype=int)
    uniq, inv = np.unique(np.asarray(certs), return_inverse=True)
    rng = np.random.default_rng(seed)
    draws: Dict[str, Dict[str, List[float]]] = {
        name: {"roc_auc": [], "pr_auc": []} for name in scores
    }
    if diff_pair:
        draws["diff"] = {"roc_auc": [], "pr_auc": []}
    for _ in range(n_boot):
        w = rng.multinomial(len(uniq), np.full(len(uniq), 1.0 / len(uniq)))[inv]
        keep = w > 0
        yk, wk = y_true[keep], w[keep]
        if yk.min() == yk.max():
            continue
        rep = {}
        for name, s in scores.items():
            sk = np.asarray(s)[keep]
            rep[name] = (
                roc_auc_score(yk, sk, sample_weight=wk),
                average_precision_score(yk, sk, sample_weight=wk),
            )
            draws[name]["roc_auc"].append(rep[name][0])
            draws[name]["pr_auc"].append(rep[name][1])
        if diff_pair:
            a, b = diff_pair
            draws["diff"]["roc_auc"].append(rep[a][0] - rep[b][0])
            draws["diff"]["pr_auc"].append(rep[a][1] - rep[b][1])

    def _ci(vals: List[float]) -> Optional[List[float]]:
        if len(vals) < 50:
            return None
        lo, hi = np.percentile(vals, [2.5, 97.5])
        return [round(float(lo), 4), round(float(hi), 4)]

    out: Dict[str, Any] = {"n_boot_valid": len(draws[next(iter(scores))]["roc_auc"]), "n_banks": int(len(uniq))}
    for name, d in draws.items():
        key = f"{diff_pair[0]}_minus_{diff_pair[1]}" if name == "diff" else name
        out[key] = {"roc_auc_ci95": _ci(d["roc_auc"]), "pr_auc_ci95": _ci(d["pr_auc"])}
    return out


def _fit_logit(X_tr: pd.DataFrame, y_tr: np.ndarray) -> Pipeline:
    pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("clf", LogisticRegression(C=0.5, max_iter=1000, solver="lbfgs")),
    ])
    pipe.fit(X_tr, y_tr)
    return pipe


def _fit_lgbm(X_tr: pd.DataFrame, y_tr: np.ndarray, seed: int = 42) -> lgb.LGBMClassifier:
    # LightGBM natively handles NaN (preserving DEPUNINS missingness without zero-imputation).
    min_child = min(100, max(10, len(X_tr) // 10))
    clf = lgb.LGBMClassifier(
        objective="binary",
        n_estimators=250,
        learning_rate=0.03,
        num_leaves=15,
        max_depth=4,
        min_child_samples=min_child,
        subsample=0.8,
        subsample_freq=1,
        colsample_bytree=0.7,
        reg_alpha=2.0,
        reg_lambda=15.0,
        random_state=seed,
        n_jobs=int(os.environ.get("LGBM_N_JOBS", "4")),
        verbose=-1,
    )
    clf.fit(X_tr, y_tr)
    return clf


def _fit_platt_and_isotonic(
    cal_probs: np.ndarray,
    cal_y: np.ndarray,
    test_probs: np.ndarray,
) -> Tuple[np.ndarray, np.ndarray]:
    """Fit Platt sigmoid and clipped piecewise-linear isotonic strictly on inner calibration slice."""
    cal_p = np.clip(cal_probs, 1e-6, 1.0 - 1e-6)
    test_p = np.clip(test_probs, 1e-6, 1.0 - 1e-6)
    if len(np.unique(cal_y)) < 2:
        return test_p, test_p

    # Platt scaling in logit space
    cal_logit = np.log(cal_p / (1.0 - cal_p)).reshape(-1, 1)
    test_logit = np.log(test_p / (1.0 - test_p)).reshape(-1, 1)
    platt = LogisticRegression(C=10.0, max_iter=500)
    platt.fit(cal_logit, cal_y)
    platt_test = platt.predict_proba(test_logit)[:, 1]

    # Piecewise-linear isotonic regression with out-of-bounds clipping
    iso = IsotonicRegression(y_min=1e-6, y_max=1.0 - 1e-6, out_of_bounds="clip")
    iso.fit(cal_p, cal_y)
    iso_test = iso.predict(test_p)
    return platt_test, iso_test


def _exit_sensitivity_frame(df: pd.DataFrame, target_col: str) -> pd.DataFrame:
    """Rows whose only reason for a NULL target is a merger exit, relabelled as 0."""
    h = target_col.rsplit("_", 1)[-1]
    exit_col, cens_col = f"exited_merger_within_{h}", f"right_censored_{h}"
    if exit_col not in df.columns:
        return df.iloc[0:0]
    m = (
        df[target_col].isna()
        & (df[exit_col] == 1)
        & (df[cens_col] == 0)
        & (df["already_failed_by_pub_date"] == 0)
    )
    out = df.loc[m].copy()
    out[target_col] = 0
    return out


def evaluate_regime(
    df: pd.DataFrame,
    regime_name: str,
    train_outcome_cutoff: str,
    inner_cal_start_year: int,
    test_start: str,
    test_end: str,
    target_col: str = "fail_within_4q",
    n_boot: int = N_BOOTSTRAP,
) -> Dict[str, Any]:
    """Run strictly out-of-time regime split with zero future outcome leakage.

    Training rows MUST have their full 4Q outcome window realized on or before
    train_outcome_cutoff: public_available_date + 365d <= train_outcome_cutoff.
    """
    cutoff_ts = pd.Timestamp(train_outcome_cutoff)
    test_s = pd.Timestamp(test_start)
    test_e = pd.Timestamp(test_end)
    # The label matures one full horizon after publication, so the embargo follows the target.
    horizon_days = {"fail_within_4q": HORIZON_4Q_DAYS, "fail_within_8q": HORIZON_8Q_DAYS}.get(target_col)
    if horizon_days is None:
        raise ValueError(f"Unknown target {target_col!r}; expected fail_within_4q or fail_within_8q")
    horizon = pd.Timedelta(days=horizon_days)

    # Only rows whose full horizon is observed. A right-censored row can carry an observed
    # failure but never an observed survival, so keeping it would bias the test cohort.
    censor_col = target_col.replace("fail_within_", "right_censored_")
    observed = df[target_col].notna()
    if censor_col in df.columns:
        observed &= df[censor_col].eq(0)
    valid = df.loc[observed].copy()
    valid[target_col] = valid[target_col].astype(int)

    # Strict outcome realization cutoff for training rows (prevents look-ahead!).
    train_mask = (valid["public_available_date"] + horizon) <= cutoff_ts
    test_mask = (valid["repdte"] >= test_s) & (valid["repdte"] <= test_e)

    train_df = valid.loc[train_mask].copy()
    test_df = valid.loc[test_mask].copy()

    # Assert strict temporal separation between training outcome realization and test origins.
    if len(train_df) > 0 and len(test_df) > 0:
        max_train_outcome = (train_df["public_available_date"] + horizon).max()
        min_test_pub = test_df["public_available_date"].min()
        if max_train_outcome > min_test_pub:
            raise AssertionError(
                f"Temporal leakage detected in {regime_name}: "
                f"max_train_outcome={max_train_outcome} > min_test_pub={min_test_pub}"
            )

    features = list(CAMELS_MODEL_FEATURES)
    X_tr, y_tr = train_df[features], train_df[target_col].to_numpy(dtype=int)
    X_te, y_te = test_df[features], test_df[target_col].to_numpy(dtype=int)
    certs_te = test_df["cert"].to_numpy()

    # Inner calibration split inside the training window. The inner-fit rows must have
    # their outcome window closed before the calibration years start (embargo), so the
    # calibrator never sees origins whose labels the inner model was trained on.
    cal_start = pd.Timestamp(f"{inner_cal_start_year}-01-01")
    inner_cal_mask = (train_df["year"] >= inner_cal_start_year).to_numpy()
    inner_fit_mask = ((train_df["public_available_date"] + horizon) <= cal_start).to_numpy()
    has_inner = (
        int(inner_fit_mask.sum()) > 100
        and int(inner_cal_mask.sum()) > 100
        and len(np.unique(y_tr[inner_fit_mask])) == 2
        and len(np.unique(y_tr[inner_cal_mask])) == 2
    )

    exit_df = _exit_sensitivity_frame(df, target_col)
    exit_df = exit_df.loc[(exit_df["repdte"] >= test_s) & (exit_df["repdte"] <= test_e)]

    models_out: Dict[str, Any] = {}
    raw_scores: Dict[str, np.ndarray] = {}
    for model_name, fitter in (("camels_logit", _fit_logit), ("regularized_lgbm", _fit_lgbm)):
        full_model = fitter(X_tr, y_tr)
        raw_test_p = full_model.predict_proba(X_te)[:, 1]
        raw_scores[model_name] = raw_test_p

        if has_inner:
            inner_model = fitter(X_tr.loc[inner_fit_mask], y_tr[inner_fit_mask])
            inner_cal_p = inner_model.predict_proba(X_tr.loc[inner_cal_mask])[:, 1]
            platt_p, iso_p = _fit_platt_and_isotonic(inner_cal_p, y_tr[inner_cal_mask], raw_test_p)
        else:
            platt_p, iso_p = raw_test_p, raw_test_p

        subgroups: Dict[str, Any] = {}
        for sg_name, flag in (("small_lt_1b", 0), ("large_ge_1b", 1)):
            sg_mask = test_df["large_bank_flag"].to_numpy() == flag
            subgroups[sg_name] = {
                "raw": compute_metrics(y_te[sg_mask], raw_test_p[sg_mask], certs_te[sg_mask]),
                "platt_calibrated": compute_metrics(y_te[sg_mask], platt_p[sg_mask], certs_te[sg_mask]),
            }

        # FIN-F3 sensitivity: merger exits counted as survivors, and exits as their own outcome.
        sensitivity: Dict[str, Any] = {"n_exit_rows": int(len(exit_df))}
        if len(exit_df) > 0:
            exit_p = full_model.predict_proba(exit_df[features])[:, 1]
            y_alt = np.concatenate([y_te, np.zeros(len(exit_df), dtype=int)])
            p_alt = np.concatenate([raw_test_p, exit_p])
            c_alt = np.concatenate([certs_te, exit_df["cert"].to_numpy()])
            sensitivity["exits_as_negatives"] = compute_metrics(y_alt, p_alt, c_alt)
            # Exit vs survivor discrimination: >0.5 means exits look riskier than survivors.
            surv = y_te == 0
            y_exit = np.concatenate([np.zeros(int(surv.sum()), dtype=int), np.ones(len(exit_df), dtype=int)])
            p_exit = np.concatenate([raw_test_p[surv], exit_p])
            sensitivity["exit_vs_survivor_roc_auc"] = round(float(roc_auc_score(y_exit, p_exit)), 6)

        models_out[model_name] = {
            "raw": compute_metrics(y_te, raw_test_p, certs_te),
            "platt_calibrated": compute_metrics(y_te, platt_p, certs_te),
            "isotonic_calibrated": compute_metrics(y_te, iso_p, certs_te),
            "subgroups": subgroups,
            "merger_exit_sensitivity": sensitivity,
        }

    bootstrap: Dict[str, Any] = {}
    if n_boot > 0 and 0 < y_te.sum() < len(y_te):
        bootstrap["all"] = bank_cluster_bootstrap(
            y_te, raw_scores, certs_te, n_boot=n_boot,
            diff_pair=("regularized_lgbm", "camels_logit"),
        )
        large = test_df["large_bank_flag"].to_numpy() == 1
        if 0 < y_te[large].sum() < large.sum():
            bootstrap["large_ge_1b"] = bank_cluster_bootstrap(
                y_te[large], {k: v[large] for k, v in raw_scores.items()}, certs_te[large],
                n_boot=n_boot, diff_pair=("regularized_lgbm", "camels_logit"),
            )

    pos_test = test_df.loc[y_te == 1]
    neg_test = test_df.loc[y_te == 0]

    def _med(frame: pd.DataFrame, col: str) -> Optional[float]:
        return round(float(frame[col].median()), 4) if frame[col].notna().any() else None

    forensics = {
        "failed_rows_median_uninsured_share": _med(pos_test, "uninsured_deposit_share"),
        "healthy_rows_median_uninsured_share": _med(neg_test, "uninsured_deposit_share"),
        "failed_rows_median_ncl_ratio_pct": _med(pos_test, "noncurrent_loans_ratio"),
        "healthy_rows_median_ncl_ratio_pct": _med(neg_test, "noncurrent_loans_ratio"),
        "failed_rows_median_tier1_lev_pct": _med(pos_test, "tier1_leverage_ratio"),
        "distinct_failed_banks_in_test": int(pos_test["cert"].nunique()),
    }

    return {
        "regime": regime_name,
        "train_outcome_cutoff": train_outcome_cutoff,
        "train_rows": int(len(train_df)),
        "train_positives": int(y_tr.sum()),
        "train_distinct_failed_banks": int(train_df.loc[y_tr == 1, "cert"].nunique()),
        "test_window_repdte": [test_start, test_end],
        "test_rows": int(len(test_df)),
        "test_positives": int(y_te.sum()),
        "test_distinct_failed_banks": int(pos_test["cert"].nunique()),
        "inner_calibration_used": has_inner,
        "inner_calibration_embargo": f"inner-fit outcomes closed by {cal_start.date()}",
        "forensics": forensics,
        "models": models_out,
        "bank_cluster_bootstrap": bootstrap,
    }


def run_regime_shift_suite(fact_path: Path, metrics_out: Path) -> Dict[str, Any]:
    df = pd.read_parquet(fact_path)
    results = {
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "publication_lag_days": PUBLICATION_LAG_DAYS,
        "horizon_days": HORIZON_4Q_DAYS,
        "features_used": list(CAMELS_MODEL_FEATURES),
        "regimes": {
            "gfc_2008_2010": evaluate_regime(
                df,
                regime_name="2008 GFC Stress Test (Train realized <= 2007-12-31 -> Test 2008-2010)",
                train_outcome_cutoff="2007-12-31",
                inner_cal_start_year=2005,
                test_start="2008-03-31",
                test_end="2010-12-31",
            ),
            "regional_crisis_2023_2025": evaluate_regime(
                df,
                regime_name="2023 Regional Bank Crisis Stress Test (Train realized <= 2022-12-31 -> Test 2022Q4-2025Q4)",
                train_outcome_cutoff="2022-12-31",
                inner_cal_start_year=2018,
                test_start="2022-12-31",
                test_end="2025-12-31",
            ),
        },
    }
    metrics_out = Path(metrics_out)
    metrics_out.parent.mkdir(parents=True, exist_ok=True)
    metrics_out.write_text(json.dumps(results, indent=2, sort_keys=True), encoding="utf-8")
    return results


if __name__ == "__main__":
    fact_file = Path.home() / "KaggleData" / "finance" / "opp08_fdic" / "processed" / "fact_bank_quarter.parquet"
    out_file = Path(__file__).resolve().parent / "artifacts" / "regime_shift_metrics.json"
    res = run_regime_shift_suite(fact_file, out_file)
    print(json.dumps(res, indent=2))

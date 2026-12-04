"""Canonical FDIC BankFind Suite schema definitions and reporting-era constants.

All dollar-denominated Call Report fields from FDIC /api/financials are in
THOUSANDS of USD (verified live 2026-11-26: JPMorgan CERT=628 2023Q1 ASSET=3,267,963,000 -> $3.268T).
Ratio fields (ROA, ROE, NIMY, EQV, NCLNLSR, RBC1AAJ, IDT1RWAJR, IDT1CER, RBCRWAJ, EEFFR)
are reported in percentage points (e.g. 8.60 = 8.60%).
"""
from __future__ import annotations

from typing import Tuple

FDIC_API_BASE = "https://banks.data.fdic.gov/api"

INSTITUTION_FIELDS: Tuple[str, ...] = (
    "CERT",
    "NAME",
    "ACTIVE",
    "BKCLASS",
    "STALP",
    "ESTYMD",
    "INACTIVE",
    "DATEUPDT",
)

FAILURE_FIELDS: Tuple[str, ...] = (
    "CERT",
    "NAME",
    "FAILDATE",
    "SAVR",
    "RESTYPE",
    "COST",
    "QBFASSET",
    "QBFDEP",
    "CITYST",
)

FINANCIAL_FIELDS: Tuple[str, ...] = (
    "CERT",
    "REPDTE",
    "ASSET",
    "DEP",
    "DEPINS",
    "DEPUNINS",
    "COREDEP",
    "EQ",
    "LNLSNET",
    "SC",
    "CHBAL",
    "NAASSET",
    "P9ASSET",
    "P3ASSET",
    "RBC1AAJ",
    "IDT1RWAJR",
    "IDT1CER",
    "RBCRWAJ",
    "CBLRIND",
    "NCLNLSR",
    "EQV",
    "ROA",
    "ROE",
    "NIMY",
    "EEFFR",
    "NETINC",
)

# Strictly enforced Call Report publication lag (days after REPDTE).
# Banks have ~30-45 days after quarter-end to file FFIEC Call Reports.
# Features from REPDTE are treated as publicly observable only at REPDTE + 45 days.
PUBLICATION_LAG_DAYS = 45
HORIZON_4Q_DAYS = 365
HORIZON_8Q_DAYS = 730

# Basel III CET1 (IDT1CER) became effective in 2015Q1; earlier rows contain 0 sentinels.
BASEL_III_CET1_START = "2015-03-31"
# Community Bank Leverage Ratio (CBLRIND) became effective in 2020Q1.
CBLR_START = "2020-03-31"
# $1B asset threshold in thousands of USD (FDIC Call Report unit).
LARGE_BANK_ASSET_THOUSANDS = 1_000_000.0

# Hard storage cap for local raw + processed pull (bytes).
MAX_LOCAL_BYTES = 180 * 1024 * 1024

CAMELS_MODEL_FEATURES: Tuple[str, ...] = (
    "log_asset",
    "equity_to_assets",
    "tier1_leverage_ratio",
    "tier1_rbc_ratio",
    "noncurrent_loans_ratio",
    "past_due_90_to_assets",
    "nonaccrual_to_assets",
    "loans_to_assets",
    "securities_to_assets",
    "cash_to_assets",
    "roa",
    "roe",
    "nim",
    "efficiency_ratio",
    "uninsured_deposit_share",
    "depunins_missing_flag",
    "noncore_deposit_share",
    "cash_to_uninsured_dep",
    "cblr_elected_flag",
    "qoq_asset_growth",
    "yoy_deposit_growth",
    "yoy_loan_growth",
)

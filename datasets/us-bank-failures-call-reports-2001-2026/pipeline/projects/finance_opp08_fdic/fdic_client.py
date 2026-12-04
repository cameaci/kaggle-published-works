"""Read-only FDIC BankFind Suite API client with bounded pagination and size guards."""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence

import pandas as pd
import requests

from .schema import (
    FAILURE_FIELDS,
    FDIC_API_BASE,
    FINANCIAL_FIELDS,
    INSTITUTION_FIELDS,
    MAX_LOCAL_BYTES,
)


class FDICClientError(RuntimeError):
    """Raised when an FDIC API pull fails or exceeds local storage bounds."""


def directory_size_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())


class FDICClient:
    """Polite, read-only client for https://banks.data.fdic.gov/api."""

    def __init__(
        self,
        base_url: str = FDIC_API_BASE,
        timeout: int = 45,
        max_retries: int = 4,
        min_delay_sec: float = 0.15,
        session: Optional[requests.Session] = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self.min_delay_sec = min_delay_sec
        self.session = session or requests.Session()
        self.session.headers.setdefault("User-Agent", "KaggleLab-OPP08-Research/1.0")
        self._last_req = 0.0

    def _get(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        for attempt in range(self.max_retries):
            elapsed = time.monotonic() - self._last_req
            if elapsed < self.min_delay_sec:
                time.sleep(self.min_delay_sec - elapsed)
            self._last_req = time.monotonic()
            try:
                resp = self.session.get(url, params=params, timeout=self.timeout)
                if resp.status_code in (429, 500, 502, 503, 504):
                    raise requests.HTTPError(f"HTTP {resp.status_code}", response=resp)
                resp.raise_for_status()
                return resp.json()
            except (requests.RequestException, ValueError) as exc:
                if attempt == self.max_retries - 1:
                    raise FDICClientError(f"FDIC request failed for {url} ({params}): {exc}") from exc
                time.sleep(1.5 * (2**attempt))
        raise FDICClientError(f"Unreachable retry state for {url}")

    def fetch_paginated(
        self,
        endpoint: str,
        fields: Sequence[str],
        filters: Optional[str] = None,
        sort_by: Optional[str] = None,
        sort_order: str = "ASC",
        page_size: int = 10_000,
    ) -> List[Dict[str, Any]]:
        rows: List[Dict[str, Any]] = []
        offset = 0
        total: Optional[int] = None
        field_str = ",".join(fields)
        while total is None or offset < total:
            params: Dict[str, Any] = {
                "fields": field_str,
                "limit": page_size,
                "offset": offset,
                "format": "json",
            }
            if filters:
                params["filters"] = filters
            if sort_by:
                params["sort_by"] = sort_by
                params["sort_order"] = sort_order
            payload = self._get(endpoint, params)
            meta = payload.get("meta") or {}
            total = int(meta.get("total", 0))
            batch = [item["data"] for item in payload.get("data", []) if "data" in item]
            if not batch:
                break
            rows.extend(batch)
            offset += len(batch)
            if len(batch) < page_size:
                break
        return rows

    def fetch_institutions(self) -> pd.DataFrame:
        rows = self.fetch_paginated("institutions", INSTITUTION_FIELDS, sort_by="CERT")
        return pd.DataFrame(rows)

    def fetch_failures(self) -> pd.DataFrame:
        rows = self.fetch_paginated("failures", FAILURE_FIELDS, sort_by="FAILDATE")
        return pd.DataFrame(rows)

    def fetch_financials_year(self, year: int) -> pd.DataFrame:
        flt = f"REPDTE:[{year}0101 TO {year}1231]"
        rows = self.fetch_paginated("financials", FINANCIAL_FIELDS, filters=flt, sort_by="REPDTE")
        return pd.DataFrame(rows)

    def pull_all_to_dir(
        self,
        out_dir: Path,
        start_year: int = 2001,
        end_year: int = 2026,
        max_bytes: int = MAX_LOCAL_BYTES,
    ) -> Dict[str, Any]:
        """Pull institutions, failures, and yearly financials into Parquet under <180 MB."""
        out_dir = Path(out_dir)
        raw_dir = out_dir / "raw"
        raw_dir.mkdir(parents=True, exist_ok=True)

        inst_path = raw_dir / "institutions.parquet"
        if not inst_path.exists():
            inst_df = self.fetch_institutions()
            inst_df.to_parquet(inst_path, index=False, compression="zstd")

        fail_path = raw_dir / "failures.parquet"
        if not fail_path.exists():
            fail_df = self.fetch_failures()
            fail_df.to_parquet(fail_path, index=False, compression="zstd")

        fin_dir = raw_dir / "financials_by_year"
        fin_dir.mkdir(parents=True, exist_ok=True)
        yearly_counts: Dict[int, int] = {}
        for year in range(start_year, end_year + 1):
            ypath = fin_dir / f"financials_{year}.parquet"
            if not ypath.exists():
                df_y = self.fetch_financials_year(year)
                if len(df_y) > 0:
                    df_y.to_parquet(ypath, index=False, compression="zstd")
                yearly_counts[year] = len(df_y)
            else:
                yearly_counts[year] = len(pd.read_parquet(ypath, columns=["CERT"]))
            used = directory_size_bytes(raw_dir)
            if used > max_bytes:
                raise FDICClientError(
                    f"Storage cap exceeded during pull at year {year}: {used} B > {max_bytes} B"
                )

        return {
            "raw_dir": str(raw_dir),
            "total_bytes": directory_size_bytes(out_dir),
            "yearly_financial_rows": yearly_counts,
        }

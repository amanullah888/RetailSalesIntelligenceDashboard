"""CSV ingestion, type inference, data cleaning, and quality reporting."""

import io
import re
import pandas as pd
import numpy as np
from typing import Union


class DataProcessor:
    """Load and clean a retail sales CSV into an analysis-ready DataFrame."""

    def __init__(self):
        self._quality_log: list[dict] = []
        self._raw_rows    = 0
        self._raw_cols    = 0
        self._missing_raw = 0
        self._duplicates  = 0

    # ── Public API ────────────────────────────────────────────────────────

    def load_and_clean(
        self,
        source: Union[io.IOBase, pd.DataFrame],
        is_dataframe: bool = False,
    ) -> pd.DataFrame:
        """Run the full cleaning pipeline and return a tidy DataFrame."""
        df = source.copy() if is_dataframe else self._read_csv(source)

        self._raw_rows    = len(df)
        self._raw_cols    = len(df.columns)
        self._missing_raw = int(df.isnull().sum().sum())
        self._duplicates  = int(df.duplicated().sum())

        df = self._normalize_columns(df)
        df = self._drop_duplicates(df)
        df = self._coerce_dates(df)
        df = self._coerce_numerics(df)
        df = self._impute_missing(df)
        df = self._add_derived(df)

        return df

    def quality_report(self) -> dict:
        return {
            "rows":       self._raw_rows,
            "cols":       self._raw_cols,
            "missing":    self._missing_raw,
            "duplicates": self._duplicates,
            "fixes":      self._quality_log,
        }

    # ── Private helpers ───────────────────────────────────────────────────

    def _read_csv(self, source) -> pd.DataFrame:
        try:
            return pd.read_csv(source, encoding="utf-8")
        except UnicodeDecodeError:
            source.seek(0)
            return pd.read_csv(source, encoding="latin-1")

    def _normalize_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        df.columns = (
            df.columns
              .str.strip()
              .str.lower()
              .str.replace(r"[\s\-/]+", "_", regex=True)
              .str.replace(r"[^\w]", "", regex=True)
        )
        return df

    def _drop_duplicates(self, df: pd.DataFrame) -> pd.DataFrame:
        n = df.duplicated().sum()
        if n:
            df = df.drop_duplicates()
            self._log(f"Removed {n:,} duplicate rows", "ok")
        return df

    def _coerce_dates(self, df: pd.DataFrame) -> pd.DataFrame:
        date_keywords = ("date", "time", "created", "updated", "ordered", "shipped")
        for col in df.columns:
            if any(kw in col for kw in date_keywords):
                converted = pd.to_datetime(df[col], errors="coerce")
                success_rate = converted.notna().mean()
                if success_rate >= 0.7:
                    bad = int(converted.isnull().sum())
                    df[col] = converted
                    msg = f"'{col}' parsed as datetime"
                    if bad:
                        msg += f" ({bad} unparseable → NaT)"
                    self._log(msg, "ok" if bad == 0 else "warning")
        return df

    def _coerce_numerics(self, df: pd.DataFrame) -> pd.DataFrame:
        for col in df.select_dtypes(include="object").columns:
            cleaned = (
                df[col].astype(str)
                       .str.strip()
                       .str.replace(r"[\$,€£¥\s%]", "", regex=True)
                       .str.replace(r"\((\d+\.?\d*)\)", r"-\1", regex=True)
            )
            converted = pd.to_numeric(cleaned, errors="coerce")
            orig_non_null = df[col].notna().sum()
            conv_non_null = converted.notna().sum()
            if orig_non_null > 0 and conv_non_null / max(orig_non_null, 1) >= 0.80:
                df[col] = converted
                self._log(f"'{col}' converted to numeric", "ok")
        return df

    def _impute_missing(self, df: pd.DataFrame) -> pd.DataFrame:
        for col in df.select_dtypes(include="number").columns:
            n = int(df[col].isnull().sum())
            if n:
                df[col] = df[col].fillna(df[col].median())
                self._log(f"'{col}': {n} nulls filled with median", "warning")
        for col in df.select_dtypes(include="object").columns:
            n = int(df[col].isnull().sum())
            if n:
                df[col] = df[col].fillna("Unknown")
                self._log(f"'{col}': {n} nulls filled with 'Unknown'", "warning")
        return df

    def _add_derived(self, df: pd.DataFrame) -> pd.DataFrame:
        """Attach helper columns used across charts."""
        for col in df.columns:
            if pd.api.types.is_datetime64_any_dtype(df[col]):
                df["_year"]        = df[col].dt.year
                df["_month"]       = df[col].dt.month
                df["_quarter"]     = df[col].dt.quarter
                df["_month_label"] = df[col].dt.to_period("M").dt.to_timestamp()
                break

        sales_col  = next((c for c in df.columns if c in ("sales", "revenue", "amount", "total")), None)
        profit_col = next((c for c in df.columns if c in ("profit", "net_profit", "gross_profit")), None)
        if sales_col and profit_col:
            df["_profit_margin_pct"] = np.where(
                df[sales_col] != 0,
                (df[profit_col] / df[sales_col] * 100).round(2),
                0,
            )
        return df

    def _log(self, message: str, severity: str = "ok"):
        self._quality_log.append({"message": message, "severity": severity})

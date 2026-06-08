"""KPI computation, RFM segmentation, and tabular report generation."""

import io
import pandas as pd
import numpy as np
from datetime import datetime

# Auto-detection hint lists (lowercase, underscore-normalised column names)
_DATE     = ["order_date", "date", "transaction_date", "sale_date", "ship_date"]
_SALES    = ["sales", "revenue", "amount", "total", "sale_amount", "net_sales", "gross_sales"]
_PROFIT   = ["profit", "net_profit", "gross_profit", "earnings"]
_QTY      = ["quantity", "qty", "units", "units_sold"]
_CUSTOMER = ["customer_id", "customer", "client_id", "cust_id"]
_REGION   = ["region", "state", "country", "territory", "area"]
_CATEGORY = ["category", "product_category", "department"]
_PRODUCT  = ["product_name", "product", "item", "sku"]
_SEGMENT  = ["segment", "customer_segment", "tier", "customer_type"]


def _col(df: pd.DataFrame, hints: list) -> str:
    for h in hints:
        if h in df.columns:
            return h
    return None


class AnalyticsEngine:
    """Computes KPIs, RFM scores, and summary tables for a sales DataFrame."""

    def __init__(self, df: pd.DataFrame):
        self.df = df
        self.sales_col    = _col(df, _SALES)
        self.profit_col   = _col(df, _PROFIT)
        self.qty_col      = _col(df, _QTY)
        self.date_col     = _col(df, _DATE)
        self.customer_col = _col(df, _CUSTOMER)
        self.region_col   = _col(df, _REGION)
        self.cat_col      = _col(df, _CATEGORY)
        self.product_col  = _col(df, _PRODUCT)
        self.segment_col  = _col(df, _SEGMENT)

    # ── KPIs ──────────────────────────────────────────────────────────────

    def compute_kpis(self) -> dict:
        df   = self.df
        kpis = {}

        kpis["revenue"]         = float(df[self.sales_col].sum())  if self.sales_col  else 0.0
        kpis["profit"]          = float(df[self.profit_col].sum()) if self.profit_col else 0.0
        kpis["orders"]          = len(df)
        kpis["avg_order_value"] = kpis["revenue"] / max(kpis["orders"], 1)
        kpis["profit_margin"]   = (kpis["profit"] / kpis["revenue"] * 100) if kpis["revenue"] else 0.0

        if self.qty_col:
            kpis["units_sold"] = int(df[self.qty_col].sum())

        # Period-over-period growth: split dataset at midpoint date
        if self.date_col and pd.api.types.is_datetime64_any_dtype(df[self.date_col]):
            mid    = df[self.date_col].median()
            first  = df[df[self.date_col] <  mid]
            second = df[df[self.date_col] >= mid]
            rev1   = first[self.sales_col].sum()  if self.sales_col  else 0
            rev2   = second[self.sales_col].sum() if self.sales_col  else 0
            pro1   = first[self.profit_col].sum() if self.profit_col else 0
            pro2   = second[self.profit_col].sum()if self.profit_col else 0
            kpis["revenue_growth"] = ((rev2 - rev1) / rev1 * 100) if rev1 != 0 else None
            kpis["profit_growth"]  = ((pro2 - pro1) / pro1 * 100) if pro1 != 0 else None

        return kpis

    # ── RFM segmentation ──────────────────────────────────────────────────

    def rfm_analysis(self):
        if not all([self.customer_col, self.date_col, self.sales_col]):
            return None
        df = self.df.copy()
        if not pd.api.types.is_datetime64_any_dtype(df[self.date_col]):
            return None

        snapshot = df[self.date_col].max() + pd.Timedelta(days=1)
        rfm = df.groupby(self.customer_col).agg(
            recency  =(self.date_col,  lambda x: (snapshot - x.max()).days),
            frequency=(self.date_col,  "count"),
            monetary =(self.sales_col, "sum"),
        ).reset_index()

        # Score via rank to avoid qcut duplicate-edge failures
        try:
            rfm["r_score"] = pd.qcut(rfm["recency"].rank(method="first"),
                                     4, labels=[4, 3, 2, 1]).astype(int)
            rfm["f_score"] = pd.qcut(rfm["frequency"].rank(method="first"),
                                     4, labels=[1, 2, 3, 4]).astype(int)
            rfm["m_score"] = pd.qcut(rfm["monetary"].rank(method="first"),
                                     4, labels=[1, 2, 3, 4]).astype(int)
        except Exception:
            return None

        rfm["rfm_score"] = rfm["r_score"] + rfm["f_score"] + rfm["m_score"]
        rfm["rfm_segment"] = rfm["rfm_score"].apply(self._rfm_label)
        return rfm

    @staticmethod
    def _rfm_label(score: int) -> str:
        if score >= 10: return "Champions"
        if score >= 8:  return "Loyal Customers"
        if score >= 6:  return "Potential Loyalists"
        if score >= 4:  return "At Risk"
        return "Lost"

    # ── Summary tables ────────────────────────────────────────────────────

    def product_table(self):
        if not self.product_col or not self.sales_col:
            return None
        agg_spec = {self.sales_col: "sum"}
        if self.profit_col: agg_spec[self.profit_col] = "sum"
        if self.qty_col:    agg_spec[self.qty_col]    = "sum"

        tbl = (
            self.df.groupby(self.product_col)
                   .agg(agg_spec)
                   .round(2)
                   .sort_values(self.sales_col, ascending=False)
                   .reset_index()
        )
        rename = {
            self.product_col: "Product",
            self.sales_col:   "Revenue ($)",
        }
        if self.profit_col: rename[self.profit_col] = "Profit ($)"
        if self.qty_col:    rename[self.qty_col]    = "Units Sold"
        tbl = tbl.rename(columns=rename)

        if "Profit ($)" in tbl.columns:
            tbl["Margin %"] = (tbl["Profit ($)"] / tbl["Revenue ($)"] * 100).round(1)

        return tbl

    def regional_table(self):
        if not self.region_col or not self.sales_col:
            return None
        agg_spec = {self.sales_col: "sum"}
        if self.profit_col: agg_spec[self.profit_col] = "sum"
        if self.qty_col:    agg_spec[self.qty_col]    = "sum"

        tbl = (
            self.df.groupby(self.region_col)
                   .agg(agg_spec)
                   .round(2)
                   .sort_values(self.sales_col, ascending=False)
                   .reset_index()
                   .rename(columns={
                       self.region_col: "Region",
                       self.sales_col:  "Revenue ($)",
                       **(({self.profit_col: "Profit ($)"}) if self.profit_col else {}),
                       **(({self.qty_col:    "Units Sold"}) if self.qty_col    else {}),
                   })
        )
        if "Profit ($)" in tbl.columns:
            tbl["Margin %"] = (tbl["Profit ($)"] / tbl["Revenue ($)"] * 100).round(1)

        # Order count
        order_counts = self.df.groupby(self.region_col).size().reset_index(name="Orders")
        order_counts = order_counts.rename(columns={self.region_col: "Region"})
        tbl = tbl.merge(order_counts, on="Region", how="left")
        return tbl

    # ── Text report ───────────────────────────────────────────────────────

    def summary_report(self) -> str:
        kpis = self.compute_kpis()
        lines = [
            "=" * 50,
            "   RETAIL SALES INTELLIGENCE — KPI REPORT",
            f"   Generated : {datetime.now():%Y-%m-%d %H:%M}",
            "=" * 50,
            f"  Total Revenue    : ${kpis.get('revenue', 0):>13,.2f}",
            f"  Total Profit     : ${kpis.get('profit',  0):>13,.2f}",
            f"  Profit Margin    : {kpis.get('profit_margin', 0):>13.1f}%",
            f"  Total Orders     : {kpis.get('orders',   0):>14,}",
            f"  Avg Order Value  : ${kpis.get('avg_order_value', 0):>13,.2f}",
        ]
        if kpis.get("units_sold"):
            lines.append(f"  Units Sold       : {kpis['units_sold']:>14,}")
        if kpis.get("revenue_growth") is not None:
            lines.append(f"  Revenue Growth   : {kpis['revenue_growth']:>13.1f}%")
        if kpis.get("profit_growth") is not None:
            lines.append(f"  Profit Growth    : {kpis['profit_growth']:>13.1f}%")

        prod_tbl = self.product_table()
        if prod_tbl is not None:
            lines += ["", "-" * 50, "  TOP 10 PRODUCTS BY REVENUE", "-" * 50]
            lines.append(prod_tbl.head(10).to_string(index=False))

        reg_tbl = self.regional_table()
        if reg_tbl is not None:
            lines += ["", "-" * 50, "  REGIONAL PERFORMANCE", "-" * 50]
            lines.append(reg_tbl.to_string(index=False))

        lines.append("\n" + "=" * 50)
        return "\n".join(lines)

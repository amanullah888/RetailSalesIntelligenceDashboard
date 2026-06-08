"""SQLite integration — store, query, and export sales data."""

import os
import sqlite3
import tempfile
import pandas as pd


class DatabaseManager:
    """Thin wrapper around SQLite for persisting and querying sales data."""

    TABLE = "sales"

    def __init__(self, db_path: str = None):
        self.db_path = db_path or os.path.join(tempfile.gettempdir(), "retail_sales_dash.db")

    # ── Write ─────────────────────────────────────────────────────────────

    def store_data(self, df: pd.DataFrame) -> None:
        """Persist DataFrame, replacing any existing data."""
        with sqlite3.connect(self.db_path) as conn:
            df.to_sql(self.TABLE, conn, if_exists="replace", index=False)

    # ── Read ──────────────────────────────────────────────────────────────

    def query(self, sql: str) -> pd.DataFrame:
        """Execute arbitrary SQL and return results as a DataFrame."""
        with sqlite3.connect(self.db_path) as conn:
            return pd.read_sql_query(sql, conn)

    def sample(self, n: int = 10) -> pd.DataFrame:
        return self.query(f"SELECT * FROM {self.TABLE} LIMIT {n}")

    def table_schema(self) -> pd.DataFrame:
        return self.query(f"PRAGMA table_info({self.TABLE})")

    def row_count(self) -> int:
        try:
            return self.query(f"SELECT COUNT(*) AS n FROM {self.TABLE}").iloc[0, 0]
        except Exception:
            return 0

    # ── Export ────────────────────────────────────────────────────────────

    def export_bytes(self) -> bytes:
        """Return the raw SQLite file bytes for download."""
        if not os.path.exists(self.db_path):
            return b""
        with open(self.db_path, "rb") as f:
            return f.read()

    # ── Convenience queries ───────────────────────────────────────────────

    def top_products(self, limit: int = 10) -> pd.DataFrame:
        return self.query(f"""
            SELECT product_name, ROUND(SUM(sales), 2) AS total_revenue,
                   ROUND(SUM(profit), 2) AS total_profit, COUNT(*) AS orders
            FROM {self.TABLE}
            GROUP BY product_name
            ORDER BY total_revenue DESC
            LIMIT {limit}
        """)

    def revenue_by_region(self) -> pd.DataFrame:
        return self.query(f"""
            SELECT region, ROUND(SUM(sales), 2) AS revenue,
                   ROUND(SUM(profit), 2) AS profit, COUNT(*) AS orders
            FROM {self.TABLE}
            GROUP BY region
            ORDER BY revenue DESC
        """)

    def monthly_revenue(self) -> pd.DataFrame:
        return self.query(f"""
            SELECT SUBSTR(order_date, 1, 7) AS month,
                   ROUND(SUM(sales), 2) AS revenue,
                   ROUND(SUM(profit), 2) AS profit
            FROM {self.TABLE}
            WHERE order_date IS NOT NULL
            GROUP BY month
            ORDER BY month
        """)

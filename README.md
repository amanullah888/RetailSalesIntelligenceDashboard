# 📊 Retail Sales Intelligence Dashboard

An executive-level interactive dashboard built with **Python · Streamlit · Plotly · Pandas · SQLite**.

Upload any retail sales CSV and get instant KPI analysis, trend visualizations, customer segmentation, and regional performance — all in a modern dark/light UI with glassmorphism cards.

---

## Features

| Feature | Details |
|---------|---------|
| **Auto Data Cleaning** | Type coercion, currency parsing, duplicate removal, median imputation |
| **KPI Cards** | Revenue, Profit, Orders, Avg Order Value, Profit Margin, Growth % |
| **Revenue Trends** | Monthly bar chart with 3-month moving average + Year×Month heatmap |
| **Product Analysis** | Top-10 bar chart, Revenue vs Profit scatter, Category treemap |
| **Customer Segmentation** | RFM scoring (Recency · Frequency · Monetary) into 5 tiers |
| **Regional Performance** | Revenue bar, Category×Region treemap, Margin by region |
| **Profit Analysis** | Monthly profit trend, margin by category, discount impact, waterfall |
| **SQL Interface** | Live SQLite query console with preset queries |
| **Downloads** | Cleaned CSV, KPI text report, SQLite database file |
| **Dark / Light Mode** | Glassmorphism cards, responsive layout |

---

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the app

```bash
cd retail_dashboard
streamlit run app.py
```

The app opens at `http://localhost:8501`.

### 3. Load data

- **Option A** — Click **"Load Sample Dataset"** in the sidebar (2,000 synthetic rows).
- **Option B** — Upload your own CSV with columns like those below.

---

## Expected CSV Format

The app auto-detects columns by name. Supported column names (case-insensitive):

| Field | Accepted Names |
|-------|---------------|
| Date | `Order Date`, `Date`, `Transaction Date` |
| Sales | `Sales`, `Revenue`, `Amount`, `Total` |
| Profit | `Profit`, `Net Profit`, `Gross Profit` |
| Quantity | `Quantity`, `Qty`, `Units` |
| Customer | `Customer ID`, `Customer`, `Client ID` |
| Region | `Region`, `State`, `Country`, `Territory` |
| Category | `Category`, `Product Category`, `Department` |
| Product | `Product Name`, `Product`, `Item`, `SKU` |
| Segment | `Segment`, `Customer Segment`, `Tier` |
| Discount | `Discount`, `Disc`, `Discount Rate` |

The **Superstore dataset** (Kaggle) works out of the box.

---

## Project Structure

```
retail_dashboard/
├── app.py                         # Main Streamlit application
├── requirements.txt
├── README.md
├── utils/
│   ├── data_processor.py          # CSV ingestion & cleaning pipeline
│   ├── analytics.py               # KPI computation, RFM segmentation, tables
│   ├── database.py                # SQLite read/write/export
│   └── charts.py                  # All Plotly chart builders
└── sample_data/
    └── generate_sample.py         # Generates 2,000-row synthetic dataset
```

---

## Tech Stack & Resume Talking Points

- **Pandas** — data cleaning, resampling, pivot tables, groupby aggregations
- **Plotly** — interactive charts (bar, scatter, treemap, waterfall, heatmap)
- **Streamlit** — reactive web UI, caching (`@st.cache_data`), session state
- **SQLite** — persistent storage, live SQL query console
- **NumPy** — RFM quartile scoring, statistical imputation
- **Custom CSS** — glassmorphism design, dark/light theming, responsive layout

---

## Screenshot

> Run the app and use sample data to see the full dashboard.

---

## License

MIT — free to use in your portfolio.

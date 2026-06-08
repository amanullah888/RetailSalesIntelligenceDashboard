"""
Retail Sales Intelligence Dashboard
=====================================
Upload a CSV sales file and get an interactive executive-level dashboard:
  • KPI cards (Revenue, Profit, Orders, Avg Order Value, Growth)
  • Revenue & profit trends with moving averages
  • Product performance and treemaps
  • RFM customer segmentation
  • Regional breakdown
  • Profit analysis and discount impact
  • SQL database integration + downloadable reports
"""

import io
import sys
import os

import pandas as pd
import streamlit as st

# ── Page config (must be first Streamlit call) ────────────────────────────────
st.set_page_config(
    page_title="Retail Sales Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={"About": "Retail Sales Intelligence Dashboard v1.0"},
)

# Ensure utils and sample_data are importable when running from any CWD
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils.data_processor import DataProcessor
from utils.analytics import AnalyticsEngine
from utils.database import DatabaseManager
from utils.charts import ChartBuilder

# ── Column hint lists (normalised names after DataProcessor) ──────────────────
_DATE     = ["order_date","date","transaction_date","sale_date"]
_REGION   = ["region","state","country","territory"]
_CATEGORY = ["category","product_category","department"]


def _find_col(df: pd.DataFrame, hints: list) -> str:
    for h in hints:
        if h in df.columns:
            return h
    return None


# ── CSS injection ─────────────────────────────────────────────────────────────

def inject_css(dark: bool = True):
    if dark:
        bg1, bg2, txt, muted, border = "#0f1117", "#1a1d27", "#e6edf3", "#8b8d97", "rgba(255,255,255,0.1)"
    else:
        bg1, bg2, txt, muted, border = "#f0f2f6", "#ffffff", "#1c1e21", "#6c757d", "rgba(0,0,0,0.1)"

    accent, green, red = "#6c63ff", "#00d4aa", "#ff6b6b"

    st.markdown(f"""
    <style>
    /* ── Base ── */
    .stApp {{ background-color: {bg1}; }}
    .main .block-container {{ max-width: 1440px; padding-top: 0.75rem; padding-bottom: 2rem; }}

    /* ── Dashboard header ── */
    .dash-header {{
        background: linear-gradient(135deg, {accent} 0%, {green} 100%);
        padding: 1.75rem 2rem; border-radius: 16px; margin-bottom: 1.5rem;
        box-shadow: 0 8px 32px rgba(108,99,255,0.25);
    }}
    .dash-header h1 {{ color:#fff; font-size:1.9rem; font-weight:700; margin:0; letter-spacing:-0.5px; }}
    .dash-header p  {{ color:rgba(255,255,255,0.85); margin:.35rem 0 0; font-size:.95rem; }}

    /* ── KPI cards (glassmorphism) ── */
    .kpi-card {{
        background: {"rgba(255,255,255,0.06)" if dark else "rgba(255,255,255,0.9)"};
        backdrop-filter: blur(20px); -webkit-backdrop-filter: blur(20px);
        border: 1px solid {border}; border-radius: 16px;
        padding: 1.4rem 1.2rem; text-align: center;
        transition: transform .18s ease, box-shadow .18s ease;
        position: relative; overflow: hidden;
    }}
    .kpi-card:hover {{ transform: translateY(-4px); box-shadow: 0 14px 40px rgba(0,0,0,.25); }}
    .kpi-card::before {{
        content:''; position:absolute; top:0; left:0; right:0; height:3px;
        background: linear-gradient(90deg, {accent}, {green});
    }}
    .kpi-icon  {{ font-size:1.8rem; margin-bottom:.4rem; }}
    .kpi-value {{ font-size:1.75rem; font-weight:700; color:{txt}; line-height:1; }}
    .kpi-label {{ font-size:.72rem; color:{muted}; text-transform:uppercase;
                  letter-spacing:1.2px; margin-top:.35rem; }}
    .kpi-delta {{ font-size:.8rem; margin-top:.4rem; }}
    .positive  {{ color:{green}; }}
    .negative  {{ color:{red};   }}

    /* ── Section titles ── */
    .sec-title {{
        font-size:1rem; font-weight:600; color:{txt};
        margin:1.4rem 0 .75rem; padding-left:.7rem;
        border-left:3px solid {accent};
    }}

    /* ── Quality badges ── */
    .qbadge {{
        display:inline-block; padding:.2rem .65rem; border-radius:999px;
        font-size:.72rem; font-weight:600; margin:.2rem .25rem;
    }}
    .qok   {{ background:rgba(0,212,170,.15); color:{green}; border:1px solid rgba(0,212,170,.3); }}
    .qwarn {{ background:rgba(255,193,7,.15);  color:#ffc107; border:1px solid rgba(255,193,7,.3); }}

    /* ── SQL panel ── */
    .sql-result {{ background:{bg2}; border:1px solid {border}; border-radius:8px; padding:1rem; }}

    /* ── Sidebar ── */
    [data-testid="stSidebar"] {{
        background-color: {bg2};
        border-right: 1px solid {border};
    }}

    /* ── Tabs ── */
    .stTabs [data-baseweb="tab-list"] {{
        background: {bg2}; border-radius:12px; padding:4px; gap:3px;
    }}
    .stTabs [data-baseweb="tab"] {{
        border-radius:8px; color:{muted}; background:transparent; font-size:.85rem;
    }}
    .stTabs [aria-selected="true"] {{
        background:{accent} !important; color:#fff !important;
    }}

    /* ── Landing page ── */
    .landing {{ text-align:center; padding:4rem 1rem; }}
    .landing h2 {{ font-size:2.2rem; color:{txt}; margin-bottom:.75rem; }}
    .landing p  {{ font-size:1.05rem; color:{muted}; max-width:580px; margin:0 auto 2rem; }}
    </style>
    """, unsafe_allow_html=True)


# ── Landing page ──────────────────────────────────────────────────────────────

def show_landing():
    st.markdown("""
    <div class="landing">
        <h2>📊 Retail Sales Intelligence</h2>
        <p>Upload your CSV sales data and get an executive-grade interactive
           dashboard in seconds — no SQL required.</p>
    </div>""", unsafe_allow_html=True)

    features = [
        ("📁", "Auto Data Cleaning",   "Type inference, missing-value imputation, deduplication"),
        ("📈", "Revenue Trends",        "Monthly bar charts with 3-month moving averages"),
        ("🏆", "Product Analysis",      "Top performers, revenue vs profit scatter, treemaps"),
        ("👥", "RFM Segmentation",      "Champions, Loyal, At-Risk — scored by Recency/Frequency/Monetary"),
        ("🗺️", "Regional Performance", "Revenue and margin breakdown across regions"),
        ("💰", "Profit Analysis",       "Margin by category, discount impact, cumulative profit"),
    ]
    cols = st.columns(3)
    for i, (icon, title, desc) in enumerate(features):
        cols[i % 3].markdown(f"""
        <div class="kpi-card" style="text-align:left;margin-bottom:.9rem">
            <div style="font-size:1.4rem;margin-bottom:.4rem">{icon}</div>
            <strong style="font-size:.9rem">{title}</strong>
            <div style="font-size:.78rem;color:#8b8d97;margin-top:.3rem">{desc}</div>
        </div>""", unsafe_allow_html=True)

    st.markdown("""
    <div style="text-align:center;margin-top:1.5rem;color:#8b8d97;font-size:.85rem">
        ← Upload a CSV or click <strong>Use Sample Data</strong> in the sidebar
    </div>""", unsafe_allow_html=True)


# ── KPI row ───────────────────────────────────────────────────────────────────

def render_kpis(analytics: AnalyticsEngine):
    kpis = analytics.compute_kpis()

    specs = [
        ("💰", "Total Revenue",     f"${kpis.get('revenue', 0):,.0f}",         "revenue_growth"),
        ("📈", "Total Profit",      f"${kpis.get('profit',  0):,.0f}",         "profit_growth"),
        ("🛒", "Total Orders",      f"{kpis.get('orders',   0):,}",            None),
        ("🎯", "Avg Order Value",   f"${kpis.get('avg_order_value', 0):,.2f}", None),
    ]
    cols = st.columns(4)
    for col, (icon, label, value, delta_key) in zip(cols, specs):
        delta_html = ""
        if delta_key:
            d = kpis.get(delta_key)
            if d is not None:
                cls   = "positive" if d >= 0 else "negative"
                arrow = "▲" if d >= 0 else "▼"
                delta_html = f'<div class="kpi-delta {cls}">{arrow} {abs(d):.1f}% vs prior period</div>'

        col.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-icon">{icon}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-label">{label}</div>
            {delta_html}
        </div>""", unsafe_allow_html=True)

    # Extra KPIs in a second row if available
    extra = []
    if kpis.get("units_sold"):
        extra.append(("📦", "Units Sold", f"{kpis['units_sold']:,}", None))
    if kpis.get("profit_margin") is not None:
        extra.append(("📊", "Profit Margin", f"{kpis['profit_margin']:.1f}%", None))
    if extra:
        st.markdown("")
        ecols = st.columns(len(extra))
        for col, (icon, label, value, _) in zip(ecols, extra):
            col.markdown(f"""
            <div class="kpi-card">
                <div class="kpi-icon">{icon}</div>
                <div class="kpi-value">{value}</div>
                <div class="kpi-label">{label}</div>
            </div>""", unsafe_allow_html=True)


# ── Data quality expander ─────────────────────────────────────────────────────

def show_quality(processor: DataProcessor):
    report = processor.quality_report()
    if not report:
        return
    with st.expander("🔍 Data Quality Report", expanded=False):
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Raw Rows",       f"{report['rows']:,}")
        c2.metric("Columns",        report["cols"])
        c3.metric("Missing Values", f"{report['missing']:,}")
        c4.metric("Duplicates",     f"{report['duplicates']:,}")

        fixes = report.get("fixes", [])
        if fixes:
            st.markdown("**Auto-fixes applied:**")
            badges = ""
            for fix in fixes:
                cls = "qok" if fix["severity"] == "ok" else "qwarn"
                badges += f'<span class="qbadge {cls}">{fix["message"]}</span>'
            st.markdown(badges, unsafe_allow_html=True)


# ── Tab renderers ─────────────────────────────────────────────────────────────

def tab_overview(df, analytics, charts):
    st.markdown('<div class="sec-title">Key Performance Indicators</div>', unsafe_allow_html=True)
    render_kpis(analytics)

    st.markdown('<div class="sec-title">Revenue Trends</div>', unsafe_allow_html=True)
    c1, c2 = st.columns([3, 2])
    with c1:
        st.plotly_chart(charts.revenue_trend(), use_container_width=True)
    with c2:
        st.plotly_chart(charts.monthly_heatmap(), use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        st.markdown('<div class="sec-title">Revenue by Category</div>', unsafe_allow_html=True)
        st.plotly_chart(charts.category_breakdown(), use_container_width=True)
    with c4:
        st.markdown('<div class="sec-title">Order Value Distribution</div>', unsafe_allow_html=True)
        st.plotly_chart(charts.order_distribution(), use_container_width=True)


def tab_products(df, analytics, charts):
    st.markdown('<div class="sec-title">Top 10 Products by Revenue</div>', unsafe_allow_html=True)
    st.plotly_chart(charts.top_products(), use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        st.markdown('<div class="sec-title">Revenue vs Profit</div>', unsafe_allow_html=True)
        st.plotly_chart(charts.product_scatter(), use_container_width=True)
    with c2:
        st.markdown('<div class="sec-title">Category Treemap</div>', unsafe_allow_html=True)
        st.plotly_chart(charts.subcategory_treemap(), use_container_width=True)

    tbl = analytics.product_table()
    if tbl is not None:
        st.markdown('<div class="sec-title">Product Performance Table</div>', unsafe_allow_html=True)
        st.dataframe(
            tbl.style.format({
                "Revenue ($)": "${:,.2f}",
                "Profit ($)":  "${:,.2f}",
                "Margin %":    "{:.1f}%",
            }, na_rep="-"),
            use_container_width=True, height=360,
        )


def tab_customers(df, analytics, charts):
    c1, c2 = st.columns(2)
    with c1:
        st.markdown('<div class="sec-title">Revenue by Segment</div>', unsafe_allow_html=True)
        st.plotly_chart(charts.segment_pie(), use_container_width=True)
    with c2:
        st.markdown('<div class="sec-title">Segment Comparison</div>', unsafe_allow_html=True)
        st.plotly_chart(charts.segment_revenue_bar(), use_container_width=True)

    rfm = analytics.rfm_analysis()
    if rfm is not None:
        st.markdown('<div class="sec-title">RFM Customer Segmentation</div>', unsafe_allow_html=True)
        c3, c4 = st.columns([3, 2])
        with c3:
            st.plotly_chart(charts.rfm_scatter(rfm), use_container_width=True)
        with c4:
            seg = rfm["rfm_segment"].value_counts().reset_index()
            seg.columns = ["Segment", "Customers"]
            pct = (seg["Customers"] / seg["Customers"].sum() * 100).round(1)
            seg["Share"] = pct.astype(str) + "%"
            st.dataframe(seg, use_container_width=True, height=260, hide_index=True)
    else:
        st.info("RFM analysis requires Customer ID, Order Date, and Sales columns.")

    st.markdown('<div class="sec-title">Customer Lifetime Value Distribution</div>', unsafe_allow_html=True)
    st.plotly_chart(charts.clv_histogram(), use_container_width=True)


def tab_regional(df, analytics, charts):
    st.markdown('<div class="sec-title">Revenue by Region</div>', unsafe_allow_html=True)
    st.plotly_chart(charts.regional_bar(), use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        st.markdown('<div class="sec-title">Category × Region Treemap</div>', unsafe_allow_html=True)
        st.plotly_chart(charts.regional_treemap(), use_container_width=True)
    with c2:
        st.markdown('<div class="sec-title">Profit Margin by Region</div>', unsafe_allow_html=True)
        st.plotly_chart(charts.regional_margin(), use_container_width=True)

    tbl = analytics.regional_table()
    if tbl is not None:
        st.markdown('<div class="sec-title">Regional Performance Table</div>', unsafe_allow_html=True)
        st.dataframe(tbl, use_container_width=True, hide_index=True)


def tab_profit(df, analytics, charts):
    st.markdown('<div class="sec-title">Profit Trend</div>', unsafe_allow_html=True)
    st.plotly_chart(charts.profit_trend(), use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        st.markdown('<div class="sec-title">Margin by Category</div>', unsafe_allow_html=True)
        st.plotly_chart(charts.profit_margin_category(), use_container_width=True)
    with c2:
        st.markdown('<div class="sec-title">Discount vs Profit</div>', unsafe_allow_html=True)
        st.plotly_chart(charts.discount_vs_profit(), use_container_width=True)

    st.markdown('<div class="sec-title">Profit Waterfall by Category</div>', unsafe_allow_html=True)
    st.plotly_chart(charts.profit_waterfall(), use_container_width=True)


def tab_sql(db: DatabaseManager):
    st.markdown('<div class="sec-title">SQL Query Interface</div>', unsafe_allow_html=True)
    st.markdown("Table name: **`sales`** — run any `SELECT` query below.")

    preset = st.selectbox("Quick queries", [
        "SELECT * FROM sales LIMIT 20",
        "SELECT region, ROUND(SUM(sales),2) AS revenue FROM sales GROUP BY region ORDER BY revenue DESC",
        "SELECT category, COUNT(*) AS orders, ROUND(AVG(profit),2) AS avg_profit FROM sales GROUP BY category",
        "SELECT segment, ROUND(SUM(sales),2) AS revenue, ROUND(SUM(profit),2) AS profit FROM sales GROUP BY segment",
        "Custom...",
    ])
    sql = st.text_area("SQL", value="" if preset == "Custom..." else preset, height=100,
                       placeholder="SELECT * FROM sales LIMIT 10")
    if st.button("▶ Run Query", type="primary") and sql.strip():
        try:
            result = db.query(sql)
            st.success(f"{len(result):,} row(s) returned")
            st.dataframe(result, use_container_width=True)
        except Exception as e:
            st.error(f"Query error: {e}")


# ── Downloads ─────────────────────────────────────────────────────────────────

def show_downloads(df: pd.DataFrame, analytics: AnalyticsEngine, db: DatabaseManager):
    st.markdown("---")
    st.markdown('<div class="sec-title">📥 Export & Download</div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)

    csv_buf = io.StringIO()
    df.to_csv(csv_buf, index=False)
    c1.download_button(
        "⬇️  Cleaned CSV", csv_buf.getvalue(),
        "cleaned_sales.csv", "text/csv", use_container_width=True,
    )
    c2.download_button(
        "⬇️  KPI Report (TXT)", analytics.summary_report(),
        "kpi_report.txt", "text/plain", use_container_width=True,
    )
    db_bytes = db.export_bytes()
    if db_bytes:
        c3.download_button(
            "⬇️  SQLite Database", db_bytes,
            "retail_sales.db", use_container_width=True,
        )


# ── Cached data loader ────────────────────────────────────────────────────────

@st.cache_data(show_spinner="Cleaning data…")
def _load_file(file_bytes: bytes, filename: str):
    processor = DataProcessor()
    df = processor.load_and_clean(io.BytesIO(file_bytes))
    return df, processor


@st.cache_data(show_spinner="Generating sample data…")
def _load_sample():
    from sample_data.generate_sample import generate_sample_data
    processor = DataProcessor()
    df = processor.load_and_clean(generate_sample_data(), is_dataframe=True)
    return df, processor


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    # ── Session state bootstrap ──────────────────────────────────────────
    if "df" not in st.session_state:
        st.session_state.df        = None
        st.session_state.processor = None
    if "db" not in st.session_state:
        st.session_state.db = DatabaseManager()

    # ── Sidebar ──────────────────────────────────────────────────────────
    with st.sidebar:
        st.markdown("## 📊 Retail Intelligence")
        st.markdown("---")

        dark_mode = st.toggle("🌙 Dark Mode", value=True)
        inject_css(dark=dark_mode)

        st.markdown("### 📁 Data Source")
        uploaded = st.file_uploader(
            "Upload CSV", type=["csv"], label_visibility="collapsed",
            help="Standard Superstore-style or any retail sales CSV",
        )
        use_sample = st.button("🎲 Load Sample Dataset", use_container_width=True,
                               help="2,000 synthetic rows · Technology, Furniture, Office Supplies")

        # ── Load data ────────────────────────────────────────────────────
        if uploaded is not None:
            df, processor = _load_file(uploaded.read(), uploaded.name)
            st.session_state.df        = df
            st.session_state.processor = processor
            st.session_state.db.store_data(df)
        elif use_sample:
            df, processor = _load_sample()
            st.session_state.df        = df
            st.session_state.processor = processor
            st.session_state.db.store_data(df)

        df_raw = st.session_state.df

        # ── Filters (only visible when data is loaded) ────────────────────
        if df_raw is not None:
            st.markdown("---")
            st.markdown("### 🔍 Filters")

            df = df_raw.copy()
            date_col = _find_col(df, _DATE)
            if date_col and pd.api.types.is_datetime64_any_dtype(df[date_col]):
                min_d = df[date_col].min().date()
                max_d = df[date_col].max().date()
                d_range = st.date_input(
                    "📅 Date Range", (min_d, max_d), min_value=min_d, max_value=max_d,
                )
                if len(d_range) == 2:
                    df = df[
                        (df[date_col].dt.date >= d_range[0]) &
                        (df[date_col].dt.date <= d_range[1])
                    ]

            region_col = _find_col(df, _REGION)
            if region_col:
                opts = ["All"] + sorted(df[region_col].dropna().unique().tolist())
                sel  = st.selectbox("🌍 Region", opts)
                if sel != "All":
                    df = df[df[region_col] == sel]

            cat_col = _find_col(df, _CATEGORY)
            if cat_col:
                opts = ["All"] + sorted(df[cat_col].dropna().unique().tolist())
                sel  = st.selectbox("📦 Category", opts)
                if sel != "All":
                    df = df[df[cat_col] == sel]

            st.markdown("---")
            st.caption(f"**{len(df):,}** rows · **{len(df.columns)}** columns")
        else:
            df = None

    # ── Header ───────────────────────────────────────────────────────────
    if not dark_mode:
        inject_css(dark=False)

    st.markdown("""
    <div class="dash-header">
        <h1>📊 Retail Sales Intelligence Dashboard</h1>
        <p>Upload your CSV sales data to unlock interactive business insights and KPI analytics</p>
    </div>""", unsafe_allow_html=True)

    # ── No data → landing page ────────────────────────────────────────────
    if df is None or len(df) == 0:
        show_landing()
        return

    # ── Data quality report ───────────────────────────────────────────────
    if st.session_state.processor:
        show_quality(st.session_state.processor)

    # ── Analytics & chart engines ─────────────────────────────────────────
    theme     = "Dark" if dark_mode else "Light"
    analytics = AnalyticsEngine(df)
    charts    = ChartBuilder(df, theme)
    db        = st.session_state.db

    # ── Tabs ──────────────────────────────────────────────────────────────
    tabs = st.tabs([
        "📈 Overview",
        "🏆 Products",
        "👥 Customers",
        "🗺️  Regional",
        "💰 Profit",
        "🗄️  SQL",
    ])
    with tabs[0]: tab_overview(df, analytics, charts)
    with tabs[1]: tab_products(df, analytics, charts)
    with tabs[2]: tab_customers(df, analytics, charts)
    with tabs[3]: tab_regional(df, analytics, charts)
    with tabs[4]: tab_profit(df, analytics, charts)
    with tabs[5]: tab_sql(db)

    # ── Downloads ─────────────────────────────────────────────────────────
    show_downloads(df, analytics, db)


if __name__ == "__main__":
    main()

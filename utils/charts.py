"""Plotly chart builders for every dashboard tab."""

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ── Palette & theme helpers ────────────────────────────────────────────────────

PALETTE = [
    "#6c63ff", "#00d4aa", "#ff6b6b", "#ffc107",
    "#17a2b8", "#fd7e14", "#6f42c1", "#20c997",
    "#e83e8c", "#adb5bd",
]

_DARK = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor ="rgba(0,0,0,0)",
    font_color   ="#c9d1d9",
    grid         ="rgba(255,255,255,0.07)",
    line         ="rgba(255,255,255,0.15)",
)
_LIGHT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor ="rgba(248,249,250,0.6)",
    font_color   ="#212529",
    grid         ="rgba(0,0,0,0.06)",
    line         ="rgba(0,0,0,0.15)",
)


def _theme(fig: go.Figure, theme: str) -> go.Figure:
    t = _DARK if theme.lower() == "dark" else _LIGHT
    fig.update_layout(
        paper_bgcolor=t["paper_bgcolor"],
        plot_bgcolor =t["plot_bgcolor"],
        font=dict(color=t["font_color"], family="Inter, system-ui, sans-serif", size=12),
        margin=dict(l=16, r=16, t=44, b=16),
        legend=dict(bgcolor="rgba(0,0,0,0)", font_size=11),
    )
    fig.update_xaxes(gridcolor=t["grid"], linecolor=t["line"], showgrid=True)
    fig.update_yaxes(gridcolor=t["grid"], linecolor=t["line"], showgrid=True)
    return fig


# ── Column auto-detection ──────────────────────────────────────────────────────

_SALES    = ["sales","revenue","amount","total","sale_amount","net_sales"]
_PROFIT   = ["profit","net_profit","gross_profit","earnings"]
_DATE     = ["order_date","date","transaction_date","sale_date","_month_label"]
_REGION   = ["region","state","country","territory"]
_CATEGORY = ["category","product_category","department"]
_PRODUCT  = ["product_name","product","item","sku"]
_SEGMENT  = ["segment","customer_segment","tier","customer_type"]
_QTY      = ["quantity","qty","units","units_sold"]
_DISCOUNT = ["discount","disc","discount_rate"]


def _c(df: pd.DataFrame, hints: list) -> str:
    for h in hints:
        if h in df.columns:
            return h
    return None


class ChartBuilder:
    """Creates Plotly figures for all dashboard sections."""

    def __init__(self, df: pd.DataFrame, theme: str = "Dark"):
        self.df    = df
        self.theme = theme
        self.s  = _c(df, _SALES)
        self.p  = _c(df, _PROFIT)
        self.d  = _c(df, ["_month_label"] + _DATE)   # prefer derived column
        self.r  = _c(df, _REGION)
        self.ca = _c(df, _CATEGORY)
        self.pr = _c(df, _PRODUCT)
        self.q  = _c(df, _QTY)
        self.sg = _c(df, _SEGMENT)
        self.di = _c(df, _DISCOUNT)

    def _t(self, fig: go.Figure) -> go.Figure:
        return _theme(fig, self.theme)

    def _empty(self, msg: str = "Chart unavailable for this dataset") -> go.Figure:
        fig = go.Figure()
        fig.add_annotation(
            text=f"⚠️ {msg}", xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False,
            font=dict(size=13, color="#8b8d97"),
        )
        fig.update_layout(height=300)
        return self._t(fig)

    # ── Overview ──────────────────────────────────────────────────────────

    def revenue_trend(self) -> go.Figure:
        if not self.d or not self.s:
            return self._empty("Need a date and sales column")
        df = self.df.copy()
        date_col = "_month_label" if "_month_label" in df.columns else self.d
        if not pd.api.types.is_datetime64_any_dtype(df[date_col]):
            return self._empty("Date column could not be parsed")

        monthly = (df.groupby(df[date_col].dt.to_period("M").dt.to_timestamp())[self.s]
                     .sum()
                     .reset_index())
        monthly.columns = ["Date", "Revenue"]
        monthly["MA3"] = monthly["Revenue"].rolling(3, min_periods=1).mean()

        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=monthly["Date"], y=monthly["Revenue"],
            name="Monthly Revenue", marker_color=PALETTE[0], opacity=0.75,
        ))
        fig.add_trace(go.Scatter(
            x=monthly["Date"], y=monthly["MA3"],
            name="3-Month Avg", line=dict(color=PALETTE[1], width=2.5, dash="dot"),
            mode="lines",
        ))
        fig.update_layout(
            title="Monthly Revenue & 3-Month Moving Average",
            hovermode="x unified",
            legend=dict(orientation="h", y=1.12),
            yaxis_tickprefix="$",
        )
        return self._t(fig)

    def monthly_heatmap(self) -> go.Figure:
        if not self.s:
            return self._empty("No sales column")
        df = self.df.copy()
        date_col = "_month_label" if "_month_label" in df.columns else self.d
        if not date_col or not pd.api.types.is_datetime64_any_dtype(df[date_col]):
            return self._empty("Date column required")

        df["_yr"] = df[date_col].dt.year
        df["_mo"] = df[date_col].dt.month_name().str[:3]
        pivot = df.pivot_table(values=self.s, index="_yr", columns="_mo", aggfunc="sum", fill_value=0)
        order = [m for m in ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
                 if m in pivot.columns]
        pivot = pivot[order]

        fig = px.imshow(
            pivot, color_continuous_scale="Viridis",
            labels=dict(color="Revenue", x="Month", y="Year"),
            title="Revenue Heatmap",
            text_auto=".2s",
        )
        fig.update_coloraxes(colorbar_thickness=10)
        return self._t(fig)

    def category_breakdown(self) -> go.Figure:
        if not self.ca or not self.s:
            return self._empty("Need category and sales columns")
        agg = (self.df.groupby(self.ca)[self.s]
                      .sum()
                      .reset_index()
                      .sort_values(self.s, ascending=True))
        agg.columns = ["Category", "Revenue"]

        fig = px.bar(
            agg, x="Revenue", y="Category", orientation="h",
            color="Revenue", color_continuous_scale=[PALETTE[0], PALETTE[1]],
            title="Revenue by Category", text="Revenue",
        )
        fig.update_traces(texttemplate="$%{text:,.0f}", textposition="outside")
        fig.update_coloraxes(showscale=False)
        fig.update_layout(xaxis_tickprefix="$")
        return self._t(fig)

    def order_distribution(self) -> go.Figure:
        if not self.s:
            return self._empty("No sales column")
        fig = px.histogram(
            self.df, x=self.s, nbins=50,
            color_discrete_sequence=[PALETTE[2]],
            title="Order Value Distribution",
            labels={self.s: "Order Value ($)"},
        )
        fig.update_traces(marker_line_width=0.4, marker_line_color="white")
        fig.update_layout(yaxis_title="Count", xaxis_tickprefix="$")
        return self._t(fig)

    # ── Products ──────────────────────────────────────────────────────────

    def top_products(self) -> go.Figure:
        if not self.pr or not self.s:
            return self._empty("Need product and sales columns")
        top = (self.df.groupby(self.pr)[self.s]
                      .sum()
                      .nlargest(10)
                      .reset_index()
                      .sort_values(self.s))
        top.columns = ["Product", "Revenue"]
        top["Product"] = top["Product"].str[:40]  # truncate long names

        fig = px.bar(
            top, x="Revenue", y="Product", orientation="h",
            color="Revenue", color_continuous_scale=[PALETTE[0], PALETTE[1]],
            title="Top 10 Products by Revenue", text="Revenue",
        )
        fig.update_traces(texttemplate="$%{text:,.0f}", textposition="outside")
        fig.update_coloraxes(showscale=False)
        fig.update_layout(xaxis_tickprefix="$", height=420)
        return self._t(fig)

    def product_scatter(self) -> go.Figure:
        if not self.pr or not self.s or not self.p:
            return self._empty("Need product, sales, and profit columns")
        agg = self.df.groupby(self.pr).agg(
            Revenue=(self.s, "sum"),
            Profit =(self.p, "sum"),
            Orders =(self.s, "count"),
        ).reset_index()
        agg.columns = ["Product", "Revenue", "Profit", "Orders"]

        fig = px.scatter(
            agg, x="Revenue", y="Profit", size="Orders",
            hover_name="Product",
            color="Profit", color_continuous_scale=[PALETTE[2], PALETTE[1]],
            title="Revenue vs Profit  (bubble size = order count)",
            labels={"Revenue": "Revenue ($)", "Profit": "Profit ($)"},
        )
        fig.add_hline(y=0, line_dash="dot", line_color="rgba(200,200,200,0.4)")
        fig.update_coloraxes(showscale=False)
        return self._t(fig)

    def subcategory_treemap(self) -> go.Figure:
        if not self.s:
            return self._empty("No sales column")
        paths = [c for c in [self.ca, self.pr] if c]
        if not paths:
            return self._empty("No category or product column")
        fig = px.treemap(
            self.df, path=paths, values=self.s,
            color=self.s, color_continuous_scale="Viridis",
            title="Category → Product Revenue Treemap",
        )
        fig.update_coloraxes(showscale=False)
        fig.update_traces(textinfo="label+value+percent parent")
        return self._t(fig)

    # ── Customers ────────────────────────────────────────────────────────

    def segment_pie(self) -> go.Figure:
        if not self.sg or not self.s:
            return self._empty("No segment column")
        agg = self.df.groupby(self.sg)[self.s].sum().reset_index()
        agg.columns = ["Segment", "Revenue"]
        fig = px.pie(
            agg, names="Segment", values="Revenue",
            color_discrete_sequence=PALETTE,
            title="Revenue by Customer Segment", hole=0.45,
        )
        fig.update_traces(textposition="outside", textinfo="percent+label",
                          pull=[0.03] * len(agg))
        return self._t(fig)

    def segment_revenue_bar(self) -> go.Figure:
        if not self.sg or not self.s:
            return self._empty("No segment column")
        cols = {self.s: "Revenue"}
        if self.p: cols[self.p] = "Profit"
        agg = self.df.groupby(self.sg).agg({k: "sum" for k in cols}).reset_index()
        agg = agg.rename(columns=cols)
        fig = px.bar(
            agg, x=self.sg, y=list(cols.values()),
            barmode="group", color_discrete_sequence=PALETTE,
            title="Revenue & Profit by Segment",
        )
        fig.update_layout(yaxis_tickprefix="$")
        return self._t(fig)

    def rfm_scatter(self, rfm: pd.DataFrame) -> go.Figure:
        color_map = {
            "Champions":         PALETTE[1],
            "Loyal Customers":   PALETTE[0],
            "Potential Loyalists":PALETTE[4],
            "At Risk":           PALETTE[2],
            "Lost":              PALETTE[9],
        }
        fig = px.scatter(
            rfm, x="recency", y="monetary", size="frequency",
            color="rfm_segment", color_discrete_map=color_map,
            hover_data=["frequency", "rfm_score"],
            title="RFM Analysis  (Recency vs Lifetime Value)",
            labels={
                "recency":  "Recency (days since last order)",
                "monetary": "Lifetime Spend ($)",
                "rfm_segment": "Segment",
            },
        )
        return self._t(fig)

    def clv_histogram(self) -> go.Figure:
        if not self.s:
            return self._empty("No sales column")
        cid = _c(self.df, ["customer_id", "customer", "client_id", "cust_id"])
        if not cid:
            return self._empty("No customer ID column")
        clv = self.df.groupby(cid)[self.s].sum().reset_index()
        clv.columns = ["Customer", "LifetimeValue"]
        fig = px.histogram(
            clv, x="LifetimeValue", nbins=60,
            color_discrete_sequence=[PALETTE[4]],
            title="Customer Lifetime Value Distribution",
            labels={"LifetimeValue": "Total Spend ($)"},
        )
        fig.update_traces(marker_line_width=0.4, marker_line_color="white")
        fig.update_layout(xaxis_tickprefix="$")
        return self._t(fig)

    # ── Regional ─────────────────────────────────────────────────────────

    def regional_bar(self) -> go.Figure:
        if not self.r or not self.s:
            return self._empty("Need region and sales columns")
        agg = (self.df.groupby(self.r)[self.s]
                      .sum()
                      .reset_index()
                      .sort_values(self.s, ascending=False)
                      .head(20))
        agg.columns = ["Region", "Revenue"]
        fig = px.bar(
            agg, x="Region", y="Revenue",
            color="Revenue", color_continuous_scale=[PALETTE[0], PALETTE[1]],
            title="Revenue by Region (Top 20)", text="Revenue",
        )
        fig.update_traces(texttemplate="$%{text:,.0f}", textposition="outside")
        fig.update_coloraxes(showscale=False)
        fig.update_layout(yaxis_tickprefix="$")
        return self._t(fig)

    def regional_treemap(self) -> go.Figure:
        if not self.r or not self.s:
            return self._empty("Need region and sales columns")
        paths = [c for c in [self.ca, self.r] if c]
        fig = px.treemap(
            self.df, path=paths, values=self.s,
            title="Category × Region Revenue Breakdown",
            color_discrete_sequence=PALETTE,
        )
        return self._t(fig)

    def regional_margin(self) -> go.Figure:
        if not self.r or not self.s or not self.p:
            return self._empty("Need region, sales, and profit columns")
        agg = self.df.groupby(self.r).agg(
            Revenue=(self.s, "sum"), Profit=(self.p, "sum")
        ).reset_index()
        agg.columns = ["Region", "Revenue", "Profit"]
        agg["Margin %"] = (agg["Profit"] / agg["Revenue"] * 100).round(2)
        agg = agg.sort_values("Margin %", ascending=False).head(20)

        fig = px.bar(
            agg, x="Region", y="Margin %",
            color="Margin %", color_continuous_scale=[PALETTE[2], PALETTE[3], PALETTE[1]],
            title="Profit Margin % by Region", text="Margin %",
        )
        fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
        fig.add_hline(y=0, line_dash="dot", line_color="rgba(200,200,200,0.4)")
        fig.update_coloraxes(showscale=False)
        return self._t(fig)

    # ── Profit ────────────────────────────────────────────────────────────

    def profit_trend(self) -> go.Figure:
        if not self.p:
            return self._empty("No profit column")
        df = self.df.copy()
        date_col = "_month_label" if "_month_label" in df.columns else self.d
        if not date_col or not pd.api.types.is_datetime64_any_dtype(df[date_col]):
            return self._empty("Date column required")

        monthly = (df.groupby(df[date_col].dt.to_period("M").dt.to_timestamp())[self.p]
                     .sum()
                     .reset_index())
        monthly.columns = ["Date", "Profit"]
        monthly["Cumulative"] = monthly["Profit"].cumsum()
        bar_colors = [PALETTE[1] if v >= 0 else PALETTE[2] for v in monthly["Profit"]]

        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_trace(go.Bar(
            x=monthly["Date"], y=monthly["Profit"],
            name="Monthly Profit", marker_color=bar_colors, opacity=0.8,
        ), secondary_y=False)
        fig.add_trace(go.Scatter(
            x=monthly["Date"], y=monthly["Cumulative"],
            name="Cumulative Profit", line=dict(color=PALETTE[0], width=2.5),
            mode="lines+markers", marker_size=4,
        ), secondary_y=True)
        fig.update_layout(
            title="Monthly Profit & Cumulative Profit",
            hovermode="x unified",
            legend=dict(orientation="h", y=1.12),
        )
        fig.update_yaxes(tickprefix="$", secondary_y=False)
        fig.update_yaxes(tickprefix="$", secondary_y=True, showgrid=False)
        return self._t(fig)

    def profit_margin_category(self) -> go.Figure:
        if not self.ca or not self.s or not self.p:
            return self._empty("Need category, sales, and profit columns")
        agg = self.df.groupby(self.ca).agg(
            Revenue=(self.s, "sum"), Profit=(self.p, "sum")
        ).reset_index()
        agg.columns = ["Category", "Revenue", "Profit"]
        agg["Margin %"] = (agg["Profit"] / agg["Revenue"] * 100).round(2)
        agg = agg.sort_values("Margin %", ascending=False)

        fig = px.bar(
            agg, x="Category", y="Margin %",
            color="Margin %",
            color_continuous_scale=[PALETTE[2], PALETTE[3], PALETTE[1]],
            title="Profit Margin % by Category", text="Margin %",
        )
        fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
        fig.add_hline(y=0, line_dash="dot", line_color="rgba(200,200,200,0.4)")
        fig.update_coloraxes(showscale=False)
        return self._t(fig)

    def discount_vs_profit(self) -> go.Figure:
        if not self.di or not self.p:
            return self._empty("Need discount and profit columns")
        sample = self.df.sample(min(len(self.df), 1500), random_state=42)
        color_col = self.ca if self.ca else self.sg
        kwargs = dict(color=color_col, color_discrete_sequence=PALETTE) if color_col else {}
        fig = px.scatter(
            sample, x=self.di, y=self.p,
            opacity=0.55, title="Discount Rate vs Profit",
            labels={self.di: "Discount", self.p: "Profit ($)"},
            **kwargs,
        )
        fig.update_layout(yaxis_tickprefix="$")
        return self._t(fig)

    def profit_waterfall(self) -> go.Figure:
        if not self.ca or not self.p:
            return self._empty("Need category and profit columns")
        agg = (self.df.groupby(self.ca)[self.p]
                      .sum()
                      .sort_values(ascending=False)
                      .reset_index())
        total = float(agg[self.p].sum())
        x_vals   = agg[self.ca].tolist() + ["Total"]
        y_vals   = agg[self.p].tolist()  + [total]
        measures = ["relative"] * len(agg) + ["total"]

        fig = go.Figure(go.Waterfall(
            x=x_vals, y=y_vals, measure=measures,
            connector=dict(line=dict(color="rgba(150,150,150,0.3)")),
            increasing=dict(marker_color=PALETTE[1]),
            decreasing=dict(marker_color=PALETTE[2]),
            totals    =dict(marker_color=PALETTE[0]),
            textposition="outside",
            texttemplate="$%{y:,.0f}",
        ))
        fig.update_layout(title="Profit Waterfall by Category", showlegend=False,
                          yaxis_tickprefix="$")
        return self._t(fig)

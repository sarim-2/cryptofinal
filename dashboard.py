"""
dashboard.py — Real-Time Crypto Analytics Dashboard (Streamlit).
Run: streamlit run dashboard.py
"""

import time
import logging
from datetime import datetime

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from analysis import (
    full_latest_snapshot,
    market_summary,
    top_gainers,
    top_by_market_cap,
    volatility_ranking,
    price_history,
)

logger = logging.getLogger(__name__)

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="CryptoMatrix — Live Analytics",
    page_icon="₿",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Global CSS ─────────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=Syne:wght@400;600;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Syne', sans-serif;
        background-color: #050810;
        color: #E2E8F0;
    }
    .stApp { background: #050810; }

    /* Remove default padding */
    .block-container { padding-top: 1.5rem; padding-bottom: 1rem; }

    /* KPI card */
    .kpi-card {
        background: linear-gradient(135deg, #0D1321 0%, #111827 100%);
        border: 1px solid #1E293B;
        border-radius: 12px;
        padding: 1.2rem 1.4rem;
        position: relative;
        overflow: hidden;
    }
    .kpi-card::before {
        content: '';
        position: absolute; top: 0; left: 0;
        width: 3px; height: 100%;
        background: linear-gradient(180deg, #00FFA3, #00C6FF);
    }
    .kpi-label {
        font-size: 0.72rem;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        color: #64748B;
        margin-bottom: 0.3rem;
        font-family: 'Space Mono', monospace;
    }
    .kpi-value {
        font-size: 1.7rem;
        font-weight: 800;
        color: #F1F5F9;
        line-height: 1.1;
    }
    .kpi-sub {
        font-size: 0.78rem;
        color: #00FFA3;
        margin-top: 0.2rem;
        font-family: 'Space Mono', monospace;
    }
    .kpi-sub.negative { color: #F87171; }

    /* Section header */
    .section-header {
        font-size: 0.65rem;
        letter-spacing: 0.2em;
        text-transform: uppercase;
        color: #475569;
        margin-bottom: 0.8rem;
        padding-bottom: 0.4rem;
        border-bottom: 1px solid #1E293B;
        font-family: 'Space Mono', monospace;
    }

    /* Pulse dot */
    .live-dot {
        display: inline-block;
        width: 8px; height: 8px;
        border-radius: 50%;
        background: #00FFA3;
        box-shadow: 0 0 6px #00FFA3;
        animation: pulse 1.5s ease-in-out infinite;
        margin-right: 6px;
    }
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50%       { opacity: 0.3; }
    }

    /* Table styling */
    .stDataFrame { background: transparent !important; }
    thead tr th {
        background: #0D1321 !important;
        color: #64748B !important;
        font-family: 'Space Mono', monospace !important;
        font-size: 0.7rem !important;
        letter-spacing: 0.1em !important;
    }
    tbody tr td {
        background: #080D18 !important;
        color: #CBD5E1 !important;
        font-size: 0.85rem !important;
    }

    /* Hide Streamlit chrome */
    #MainMenu, footer, header { visibility: hidden; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ── Utilities ──────────────────────────────────────────────────────────────────

def fmt_billions(val: float) -> str:
    if val >= 1e12: return f"${val / 1e12:.2f}T"
    if val >= 1e9:  return f"${val / 1e9:.2f}B"
    if val >= 1e6:  return f"${val / 1e6:.2f}M"
    return f"${val:,.0f}"

def pct_color(val: float) -> str:
    return "kpi-sub" if val >= 0 else "kpi-sub negative"

def pct_sign(val: float) -> str:
    return f"+{val:.2f}%" if val >= 0 else f"{val:.2f}%"

CHART_THEME = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font_color="#94A3B8",
    font_family="Space Mono, monospace",
    xaxis=dict(gridcolor="#1E293B", linecolor="#1E293B"),
    yaxis=dict(gridcolor="#1E293B", linecolor="#1E293B"),
    margin=dict(l=0, r=0, t=30, b=0),
)


# ── Data loader ────────────────────────────────────────────────────────────────

@st.cache_data(ttl=58)
def load_dashboard_data():
    snapshot  = full_latest_snapshot()
    summary   = market_summary()
    gainers   = top_gainers(10)
    by_cap    = top_by_market_cap(10)
    volatiles = volatility_ranking(20)
    return snapshot, summary, gainers, by_cap, volatiles


# ── Header ─────────────────────────────────────────────────────────────────────

col_logo, col_title, col_status = st.columns([1, 4, 2])
with col_logo:
    st.markdown("# ₿")
with col_title:
    st.markdown("## CryptoMatrix")
    st.markdown("*Real-Time Cryptocurrency Analytics Platform*")
with col_status:
    now = datetime.utcnow().strftime("%H:%M:%S UTC")
    st.markdown(
        f'<div style="text-align:right;padding-top:1rem;">'
        f'<span class="live-dot"></span>'
        f'<span style="font-family:Space Mono;font-size:0.75rem;color:#64748B;">LIVE &nbsp;·&nbsp; {now}</span>'
        f'</div>',
        unsafe_allow_html=True,
    )

st.markdown("---")

# ── Load data ──────────────────────────────────────────────────────────────────

try:
    snapshot, summary, gainers, by_cap, volatiles = load_dashboard_data()
    data_ok = not snapshot.empty
except Exception as e:
    st.error(f"⚠️ Database connection error: {e}")
    st.info("Make sure PostgreSQL is running and ETL pipeline has been executed at least once.")
    st.stop()

if not data_ok:
    st.warning("No data found. Run `python etl_pipeline.py` to populate the database.")
    st.stop()

# ── KPI Cards ──────────────────────────────────────────────────────────────────

st.markdown('<div class="section-header">Market Overview</div>', unsafe_allow_html=True)

k1, k2, k3, k4 = st.columns(4)

with k1:
    total_cap = summary.get("total_market_cap", 0)
    st.markdown(
        f'<div class="kpi-card">'
        f'<div class="kpi-label">Total Market Cap</div>'
        f'<div class="kpi-value">{fmt_billions(total_cap)}</div>'
        f'<div class="kpi-sub">Across {len(snapshot)} coins</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

with k2:
    gainer = summary.get("highest_gainer", "N/A")
    gainer_pct = summary.get("gainer_pct", 0)
    st.markdown(
        f'<div class="kpi-card">'
        f'<div class="kpi-label">Top Gainer (24h)</div>'
        f'<div class="kpi-value">{gainer}</div>'
        f'<div class="{pct_color(gainer_pct)}">{pct_sign(gainer_pct)}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

with k3:
    volatile_coin = summary.get("most_volatile_coin", "N/A")
    vol_score = volatiles.iloc[0]["volatility_score"] if not volatiles.empty else 0
    st.markdown(
        f'<div class="kpi-card">'
        f'<div class="kpi-label">Most Volatile</div>'
        f'<div class="kpi-value">{volatile_coin}</div>'
        f'<div class="kpi-sub">Score: {vol_score:,.0f}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

with k4:
    avg_price = snapshot["current_price"].mean() if "current_price" in snapshot else 0
    avg_cap   = summary.get("average_market_cap", 0)
    st.markdown(
        f'<div class="kpi-card">'
        f'<div class="kpi-label">Avg Price</div>'
        f'<div class="kpi-value">${avg_price:,.2f}</div>'
        f'<div class="kpi-sub">Avg cap: {fmt_billions(avg_cap)}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

st.markdown("<br>", unsafe_allow_html=True)

# ── Charts Row 1 ───────────────────────────────────────────────────────────────

c1, c2 = st.columns(2)

with c1:
    st.markdown('<div class="section-header">Market Cap — Top 10</div>', unsafe_allow_html=True)
    if not by_cap.empty:
        fig = px.bar(
            by_cap,
            x="name",
            y="market_cap",
            color="market_cap",
            color_continuous_scale=["#003D99", "#00C6FF", "#00FFA3"],
        )
        fig.update_traces(marker_line_width=0)
        fig.update_layout(
            **CHART_THEME,
            showlegend=False,
            coloraxis_showscale=False,
            xaxis_title="",
            yaxis_title="Market Cap (USD)",
            height=300,
        )
        fig.update_yaxes(tickformat=".2s")
        st.plotly_chart(fig, use_container_width=True)

with c2:
    st.markdown('<div class="section-header">24h Price Change</div>', unsafe_allow_html=True)
    if not snapshot.empty:
        df_sorted = snapshot.sort_values("price_change_24h", ascending=False).head(15)
        colors    = ["#00FFA3" if v >= 0 else "#F87171" for v in df_sorted["price_change_24h"]]
        fig = go.Figure(go.Bar(
            x=df_sorted["symbol"],
            y=df_sorted["price_change_24h"],
            marker_color=colors,
            marker_line_width=0,
        ))
        fig.add_hline(y=0, line_color="#334155", line_width=1)
        fig.update_layout(
            **CHART_THEME,
            xaxis_title="",
            yaxis_title="% Change",
            height=300,
        )
        st.plotly_chart(fig, use_container_width=True)

# ── Charts Row 2 ───────────────────────────────────────────────────────────────

c3, c4 = st.columns(2)

with c3:
    st.markdown('<div class="section-header">Volume Comparison</div>', unsafe_allow_html=True)
    if not snapshot.empty:
        df_vol = snapshot.nlargest(10, "total_volume")
        fig = px.bar(
            df_vol,
            x="symbol",
            y="total_volume",
            color="total_volume",
            color_continuous_scale=["#0F2027", "#203A43", "#00C6FF"],
        )
        fig.update_traces(marker_line_width=0)
        fig.update_layout(
            **CHART_THEME,
            showlegend=False,
            coloraxis_showscale=False,
            xaxis_title="",
            yaxis_title="Volume (USD)",
            height=300,
        )
        fig.update_yaxes(tickformat=".2s")
        st.plotly_chart(fig, use_container_width=True)

with c4:
    st.markdown('<div class="section-header">Volatility Ranking</div>', unsafe_allow_html=True)
    if not volatiles.empty:
        fig = px.scatter(
            volatiles.head(15),
            x="price_change_24h",
            y="volatility_score",
            size="volatility_score",
            color="volatility_score",
            hover_name="name",
            text="symbol",
            color_continuous_scale=["#003D99", "#7C3AED", "#FF6B6B"],
        )
        fig.update_traces(textposition="top center", textfont_size=9)
        fig.update_layout(
            **CHART_THEME,
            showlegend=False,
            coloraxis_showscale=False,
            xaxis_title="24h Change (%)",
            yaxis_title="Volatility Score",
            height=300,
        )
        st.plotly_chart(fig, use_container_width=True)

# ── Historical Price Drill-Down ────────────────────────────────────────────────

st.markdown("---")
st.markdown('<div class="section-header">Price History — Drill-Down</div>', unsafe_allow_html=True)

coin_options = sorted(snapshot["coin_id"].tolist()) if not snapshot.empty else []
selected_coin = st.selectbox(
    "Select a coin to view price history",
    options=coin_options,
    format_func=lambda x: x.upper(),
)

if selected_coin:
    hist = price_history(selected_coin, limit=100)
    if not hist.empty and len(hist) > 1:
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=hist["extracted_at"],
            y=hist["current_price"],
            mode="lines+markers",
            name="Price",
            line=dict(color="#00FFA3", width=2),
            marker=dict(size=4, color="#00FFA3"),
            fill="tozeroy",
            fillcolor="rgba(0,255,163,0.05)",
        ))
        fig.update_layout(
            **CHART_THEME,
            xaxis_title="Time (UTC)",
            yaxis_title="Price (USD)",
            height=280,
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info(f"Only {len(hist)} data point(s) for {selected_coin.upper()}. Run the ETL pipeline more times to build history.")

# ── Data Table ─────────────────────────────────────────────────────────────────

st.markdown("---")
st.markdown('<div class="section-header">Live Market Table</div>', unsafe_allow_html=True)

if not snapshot.empty:
    display_cols = ["market_cap_rank", "name", "symbol", "current_price",
                    "price_change_24h", "market_cap", "total_volume", "volatility_score"]
    display_df   = snapshot[display_cols].copy()
    display_df.columns = ["Rank", "Name", "Symbol", "Price (USD)",
                           "24h Change (%)", "Market Cap", "Volume", "Volatility Score"]

    st.dataframe(
        display_df.style
            .format({
                "Price (USD)":       "${:,.4f}",
                "24h Change (%)":    "{:+.2f}%",
                "Market Cap":        "${:,.0f}",
                "Volume":            "${:,.0f}",
                "Volatility Score":  "{:,.0f}",
            })
            .background_gradient(subset=["24h Change (%)"], cmap="RdYlGn")
            .background_gradient(subset=["Volatility Score"], cmap="YlOrRd"),
        use_container_width=True,
        height=400,
    )

# ── Footer + Auto-refresh ──────────────────────────────────────────────────────

st.markdown("---")
fc1, fc2 = st.columns([3, 1])
with fc1:
    st.markdown(
        '<span style="font-family:Space Mono;font-size:0.7rem;color:#334155;">'
        'Data sourced from CoinGecko API &nbsp;·&nbsp; '
        'ETL runs every 5 minutes &nbsp;·&nbsp; '
        'Dashboard refreshes every 60 seconds'
        '</span>',
        unsafe_allow_html=True,
    )
with fc2:
    if st.button("🔄 Refresh Now"):
        st.cache_data.clear()
        st.rerun()

# Auto-refresh via meta tag
st.markdown(
    '<meta http-equiv="refresh" content="60">',
    unsafe_allow_html=True,
)

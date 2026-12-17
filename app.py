"""
APL Logistics / KWE Group — Supply Chain Profitability Dashboard.
Minimalist light-mode executive design inspired by Stripe & Notion.
Run with: streamlit run app.py
"""

from __future__ import annotations

import html
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.analytics import (
    compute_core_kpis,
    customer_contribution_analysis,
    discount_impact_diagnostics,
    market_regional_analysis,
    product_category_analysis,
    revenue_profit_overview,
    simulate_discount_scenario,
)
from src.data_cleaning import load_cleaned_dataset

# ---------------------------------------------------------------------------
# Design Tokens (Minimalist 2-Color Executive Palette + Muted Coral for Risk)
# ---------------------------------------------------------------------------
SLATE = "#1E293B"
SLATE_MUTED = "#64748B"
TEAL = "#0D9488"
CORAL = "#E11D48"
BORDER = "#E2E8F0"
BG_PAGE = "#F8FAFC"
BG_CARD = "#FFFFFF"

st.set_page_config(
    page_title="APL Logistics | Profitability & Supply Chain Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    f"""
    <style>
    .stApp {{
        background-color: {BG_PAGE};
        color: {SLATE};
    }}
    section[data-testid="stSidebar"] {{
        background-color: #F1F5F9;
        border-right: 1px solid {BORDER};
    }}
    div[data-testid="stSidebarHeader"] {{
        padding-top: 0.75rem;
        padding-bottom: 0.2rem;
        height: auto;
    }}
    div[data-testid="stSidebarUserContent"] {{
        padding-top: 0.15rem;
    }}
    .sidebar-brand {{
        display: flex;
        align-items: center;
        gap: 0.7rem;
        padding: 0.25rem 0.1rem 0.85rem 0.1rem;
        margin-bottom: 0.75rem;
        border-bottom: 1px solid {BORDER};
    }}
    .sidebar-brand-text {{
        display: flex;
        flex-direction: column;
        line-height: 1.15;
    }}
    .sidebar-brand-title {{
        font-size: 1.05rem;
        font-weight: 700;
        color: #0F172A;
        letter-spacing: -0.01em;
    }}
    .sidebar-brand-sub {{
        font-size: 0.68rem;
        font-weight: 600;
        color: #64748B;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-top: 0.15rem;
    }}
    section[data-testid="stSidebar"] div[data-testid="stExpander"] {{
        background-color: {BG_CARD};
        border-radius: 8px;
        border: 1px solid {BORDER};
    }}
    .main .block-container {{
        padding-top: 1.5rem;
        padding-bottom: 3rem;
        max-width: 1380px;
    }}
    .page-header {{
        background: linear-gradient(135deg, #F0F9FF 0%, #F0FDFA 100%);
        border: 1px solid {BORDER};
        border-left: 4px solid {TEAL};
        border-radius: 12px;
        padding: 1.25rem 1.5rem;
        margin-bottom: 1.25rem;
    }}
    .page-header h1 {{
        margin: 0;
        font-size: 1.55rem;
        font-weight: 700;
        color: {SLATE};
        letter-spacing: -0.02em;
    }}
    .page-header p {{
        margin: 0.35rem 0 0 0;
        font-size: 0.92rem;
        color: {SLATE_MUTED};
    }}
    .kpi-card {{
        background-color: {BG_CARD};
        border: 1px solid {BORDER};
        border-top: 3px solid {SLATE};
        border-radius: 10px;
        padding: 0.9rem 1rem;
        height: 132px;
        box-sizing: border-box;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
    }}
    .kpi-label {{
        font-size: 0.73rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: {SLATE_MUTED};
        margin-bottom: 0.2rem;
    }}
    .kpi-value {{
        font-size: 1.46rem;
        font-weight: 700;
        color: {SLATE};
        line-height: 1.15;
        margin-bottom: 0.25rem;
    }}
    .kpi-value.teal {{ color: {TEAL}; }}
    .kpi-value.coral {{ color: {CORAL}; }}
    .kpi-sub {{
        font-size: 0.77rem;
        color: {SLATE_MUTED};
        line-height: 1.32;
    }}
    .chart-card {{
        background-color: {BG_CARD};
        border: 1px solid {BORDER};
        border-radius: 12px;
        padding: 1rem 1.1rem 0.6rem 1.1rem;
        margin-bottom: 0.6rem;
    }}
    .takeaway-box {{
        background-color: #F8FAFC;
        border: 1px solid {BORDER};
        border-left: 3px solid {TEAL};
        border-radius: 8px;
        padding: 0.75rem 1rem;
        margin-top: 0.35rem;
        margin-bottom: 1.4rem;
        font-size: 0.88rem;
        color: {SLATE};
        line-height: 1.45;
    }}
    .section-spacer {{
        height: 0.6rem;
    }}
    div[data-testid="stTabs"] button[role="tab"] {{
        font-weight: 600;
        color: {SLATE_MUTED};
        padding: 0.65rem 1rem;
    }}
    div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {{
        color: {SLATE};
        border-bottom-color: {TEAL};
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner="Loading supply chain dataset...")
def get_dataset() -> pd.DataFrame:
    return load_cleaned_dataset()


def fmt_currency(val: float) -> str:
    sign = "-" if val < 0 else ""
    av = abs(val)
    if av >= 1_000_000:
        return f"{sign}${av / 1_000_000:,.2f}M"
    if av >= 1_000:
        return f"{sign}${av:,.0f}"
    return f"{sign}${av:,.2f}"


def render_kpi_card(
    col,
    label: str,
    value: str,
    subtitle: str,
    tone: str = "slate",
    bg_color: str = BG_CARD,
    accent_color: str = SLATE,
) -> None:
    tone_cls = f" {tone}" if tone in ("teal", "coral") else ""
    col.markdown(
        f"""
        <div class="kpi-card" style="background-color: {bg_color}; border-top: 3px solid {accent_color};">
            <div class="kpi-label">{html.escape(label)}</div>
            <div class="kpi-value{tone_cls}">{html.escape(value)}</div>
            <div class="kpi-sub">{html.escape(subtitle)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_takeaway(text: str) -> None:
    st.markdown(
        f'<div class="takeaway-box">💡 <strong>Key Takeaway:</strong> {text}</div>',
        unsafe_allow_html=True,
    )


def style_chart(fig: go.Figure, title: str, height: int = 380) -> go.Figure:
    fig.update_layout(
        title=dict(
            text=title,
            font=dict(size=15, color=SLATE, family="Inter, Segoe UI, sans-serif"),
            x=0.0,
            y=0.97,
            xanchor="left",
            yanchor="top",
        ),
        height=height,
        template="plotly_white",
        paper_bgcolor=BG_CARD,
        plot_bgcolor=BG_CARD,
        margin=dict(l=16, r=16, t=82, b=24),
        font=dict(family="Inter, Segoe UI, sans-serif", size=12, color=SLATE),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0.0,
            font=dict(size=11, color=SLATE_MUTED),
        ),
        hoverlabel=dict(bgcolor=BG_CARD, bordercolor=BORDER, font=dict(color=SLATE, size=12)),
    )
    fig.update_xaxes(showgrid=False, linecolor=BORDER, tickfont=dict(color=SLATE_MUTED))
    fig.update_yaxes(gridcolor="#F1F5F9", zerolinecolor=BORDER, tickfont=dict(color=SLATE_MUTED))
    return fig


def _init_filter_state(
    segments: list[str],
    markets: list[str],
    regions: list[str],
    categories: list[str],
    disc_bounds: tuple[int, int],
) -> None:
    defaults = {
        "flt_segments": segments,
        "flt_markets": markets,
        "flt_regions": regions,
        "flt_categories": categories,
        "flt_products": [],
        "flt_disc_range": disc_bounds,
        "flt_excl_canceled": False,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def _reset_filters(
    segments: list[str],
    markets: list[str],
    regions: list[str],
    categories: list[str],
    disc_bounds: tuple[int, int],
) -> None:
    st.session_state["flt_segments"] = segments
    st.session_state["flt_markets"] = markets
    st.session_state["flt_regions"] = regions
    st.session_state["flt_categories"] = categories
    st.session_state["flt_products"] = []
    st.session_state["flt_disc_range"] = disc_bounds
    st.session_state["flt_excl_canceled"] = False


def main() -> None:
    df = get_dataset()

    st.markdown(
        """
        <div class="page-header">
            <h1>Supply Chain Profitability &amp; Performance Overview</h1>
            <p>APL Logistics / KWE Group &mdash; Clear, interactive diagnostics across revenue, customers, products, and promotional discounts.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    all_segments = sorted(df["Customer Segment"].unique().tolist())
    all_markets = sorted(df["Market"].unique().tolist())
    all_regions = sorted(df["Order Region"].unique().tolist())
    all_categories = sorted(df["Category Name"].unique().tolist())
    disc_bounds = (
        int(round(float(df["Discount_Rate"].min()) * 100)),
        int(round(float(df["Discount_Rate"].max()) * 100)),
    )
    _init_filter_state(all_segments, all_markets, all_regions, all_categories, disc_bounds)

    # -----------------------------------------------------------------------
    # Neat, Compact Sidebar with Collapsible Expanders + Single Reset Button
    # -----------------------------------------------------------------------
    with st.sidebar:
        st.markdown(
            """<div class="sidebar-brand">
<svg width="36" height="36" viewBox="0 0 36 36" fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="APL Logistics Logo" style="flex-shrink:0;">
<defs>
<linearGradient id="aplBrandGrad" x1="0" y1="0" x2="36" y2="36" gradientUnits="userSpaceOnUse">
<stop offset="0%" stop-color="#0D9488"/>
<stop offset="100%" stop-color="#0284C7"/>
</linearGradient>
</defs>
<rect width="36" height="36" rx="9" fill="url(#aplBrandGrad)"/>
<path d="M18 7.5L26.5 12.2V21.8L18 26.5L9.5 21.8V12.2L18 7.5Z" fill="rgba(255,255,255,0.14)" stroke="#FFFFFF" stroke-width="1.6" stroke-linejoin="round"/>
<path d="M9.5 12.2L18 16.9L26.5 12.2M18 16.9V26.5" stroke="#FFFFFF" stroke-width="1.4" stroke-linejoin="round" opacity="0.75"/>
<path d="M12.5 22.5L16.5 18.8L19.5 20.8L24.5 15.2" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M21.2 15.2H24.5V18.5" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
<div class="sidebar-brand-text">
<span class="sidebar-brand-title">APL Logistics</span>
<span class="sidebar-brand-sub">Profitability Studio</span>
</div>
</div>""",
            unsafe_allow_html=True,
        )
        st.markdown("### Filters")
        st.button(
            "Reset Filters",
            on_click=_reset_filters,
            args=(all_segments, all_markets, all_regions, all_categories, disc_bounds),
            width="stretch",
        )

        with st.expander("Customer & Order Scope", expanded=True):
            selected_segments = st.multiselect(
                "Customer Segment",
                options=all_segments,
                key="flt_segments",
            )
            exclude_canceled = st.checkbox(
                "Exclude Canceled & Fraud Orders",
                key="flt_excl_canceled",
            )

        with st.expander("Geography (Market & Region)", expanded=False):
            selected_markets = st.multiselect(
                "Market",
                options=all_markets,
                key="flt_markets",
            )
            avail_regions = sorted(
                df[df["Market"].isin(selected_markets)]["Order Region"].unique().tolist()
                if selected_markets
                else all_regions
            )
            st.session_state["flt_regions"] = [
                r for r in st.session_state["flt_regions"] if r in avail_regions
            ] or avail_regions
            selected_regions = st.multiselect(
                "Order Region",
                options=avail_regions,
                key="flt_regions",
            )

        with st.expander("Product Catalog", expanded=False):
            selected_categories = st.multiselect(
                "Category Name",
                options=all_categories,
                key="flt_categories",
            )
            avail_products = sorted(
                df[df["Category Name"].isin(selected_categories)]["Product Name"].unique().tolist()
                if selected_categories
                else df["Product Name"].unique().tolist()
            )
            st.session_state["flt_products"] = [
                p for p in st.session_state["flt_products"] if p in avail_products
            ]
            selected_products = st.multiselect(
                "Specific Products (optional)",
                options=avail_products,
                key="flt_products",
                placeholder="All products included",
            )

        with st.expander("Discount Rate Range", expanded=False):
            selected_disc_range = st.slider(
                "Order Discount Rate (%)",
                min_value=disc_bounds[0],
                max_value=disc_bounds[1],
                step=1,
                key="flt_disc_range",
            )

    # Apply filters
    mask = (
        df["Customer Segment"].isin(selected_segments)
        & df["Market"].isin(selected_markets)
        & df["Order Region"].isin(selected_regions)
        & df["Category Name"].isin(selected_categories)
        & (df["Discount_Rate"] >= selected_disc_range[0] / 100.0 - 1e-6)
        & (df["Discount_Rate"] <= selected_disc_range[1] / 100.0 + 1e-6)
    )
    if selected_products:
        mask &= df["Product Name"].isin(selected_products)
    if exclude_canceled:
        mask &= ~df["Is_Canceled_Or_Fraud"]

    fdf = df[mask].copy()

    with st.sidebar:
        st.divider()
        pct_rows = (len(fdf) / len(df) * 100.0) if len(df) else 0.0
        st.caption(f"Showing **{len(fdf):,}** of **{len(df):,}** orders ({pct_rows:.1f}%)")

    if fdf.empty:
        st.info("No orders match the active filters. Click **Reset Filters** in the sidebar to restore all data.")
        return

    # -----------------------------------------------------------------------
    # 6 Self-Explanatory KPI Cards in 1 Neat Row
    # -----------------------------------------------------------------------
    kpis = compute_core_kpis(fdf)
    c1, c2, c3, c4, c5, c6 = st.columns(6, gap="small")

    render_kpi_card(
        c1,
        "Total Net Revenue",
        fmt_currency(kpis["total_net_revenue"]),
        f"Collected after {fmt_currency(kpis['total_discount'])} in discounts.",
        tone="slate",
        bg_color="#F0F9FF",
        accent_color="#0284C7",
    )
    render_kpi_card(
        c2,
        "Total Profit",
        fmt_currency(kpis["total_profit"]),
        f"Net earnings across {kpis['total_orders']:,} orders.",
        tone="teal" if kpis["total_profit"] >= 0 else "coral",
        bg_color="#ECFDF5",
        accent_color="#059669",
    )
    render_kpi_card(
        c3,
        "Profit Margin",
        f"{kpis['profit_margin_net_pct']:.2f}%",
        f"Cents kept per net dollar ({kpis['profit_margin_gross_pct']:.2f}% pre-discount).",
        tone="teal" if kpis["profit_margin_net_pct"] >= 10 else "slate",
        bg_color="#F0FDFA",
        accent_color="#0D9488",
    )
    render_kpi_card(
        c4,
        "Customer Value Index",
        f"${kpis['customer_value_index']:,.2f}",
        f"Average profit earned across {kpis['unique_customers']:,} customers.",
        tone="slate",
        bg_color="#EEF2FF",
        accent_color="#4F46E5",
    )
    render_kpi_card(
        c5,
        "Avg Category Margin",
        f"{kpis['avg_category_margin_pct']:.2f}%",
        f"Average net margin across {fdf['Category Name'].nunique()} categories.",
        tone="slate",
        bg_color="#F8FAFC",
        accent_color="#475569",
    )
    render_kpi_card(
        c6,
        "Discount Impact",
        f"-{kpis['discount_impact_ratio_pct']:.2f} pp",
        "Margin drop vs. orders sold at 0% discount.",
        tone="coral" if kpis["discount_impact_ratio_pct"] > 0 else "teal",
        bg_color="#FFF1F2",
        accent_color="#E11D48",
    )

    st.markdown('<div class="section-spacer"></div>', unsafe_allow_html=True)

    # -----------------------------------------------------------------------
    # 4 Clean Tabs (Max 2 Charts per Row + Plain-English Key Takeaways)
    # -----------------------------------------------------------------------
    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "Revenue & Profit Overview",
            "Customer Value",
            "Product & Category",
            "Discount Impact & Simulator",
        ]
    )

    # =======================================================================
    # TAB 1: Revenue & Profit Overview
    # =======================================================================
    with tab1:
        overview = revenue_profit_overview(fdf)
        markets_bundle = market_regional_analysis(fdf)

        col1, col2 = st.columns(2, gap="large")

        with col1:
            tier_df = overview["discount_tiers"]
            fig_rev = go.Figure()
            fig_rev.add_trace(
                go.Bar(
                    x=tier_df["Discount_Tier"],
                    y=tier_df["net_sales"] / 1e6,
                    name="Net Revenue ($M)",
                    marker_color=SLATE,
                    hovertemplate="%{x}<br>Net Revenue: $%{y:.2f}M<extra></extra>",
                )
            )
            fig_rev.add_trace(
                go.Bar(
                    x=tier_df["Discount_Tier"],
                    y=tier_df["profit"] / 1e6,
                    name="Profit ($M)",
                    marker_color=TEAL,
                    hovertemplate="%{x}<br>Profit: $%{y:.2f}M<extra></extra>",
                )
            )
            fig_rev.update_layout(barmode="group")
            fig_rev.update_xaxes(title_text="Discount Tier")
            fig_rev.update_yaxes(title_text="USD ($ Millions)")
            st.plotly_chart(style_chart(fig_rev, "Net Revenue vs. Profit by Discount Tier"), width="stretch")

            best_tier = tier_df.loc[tier_df["margin_net_pct"].idxmax()]
            worst_tier = tier_df.loc[tier_df["margin_net_pct"].idxmin()]
            render_takeaway(
                f"Orders with <b>{best_tier['Discount_Tier']}</b> achieve the strongest margin "
                f"(<b>{best_tier['margin_net_pct']:.2f}%</b>), while <b>{worst_tier['Discount_Tier']}</b> "
                f"yields the lowest margin (<b>{worst_tier['margin_net_pct']:.2f}%</b>) despite similar sales volume."
            )

        with col2:
            pareto_df = overview["customer_pareto"]
            fig_par = go.Figure()
            fig_par.add_trace(
                go.Scatter(
                    x=pareto_df["customer_pct"],
                    y=pareto_df["cum_profit_share_pct"],
                    name="Cumulative Profit (%)",
                    mode="lines+markers",
                    line=dict(color=TEAL, width=3),
                    marker=dict(size=6),
                    hovertemplate="Top %{x}% Customers<br>Profit Share: %{y:.1f}%<extra></extra>",
                )
            )
            fig_par.add_trace(
                go.Scatter(
                    x=pareto_df["customer_pct"],
                    y=pareto_df["cum_sales_share_pct"],
                    name="Cumulative Revenue (%)",
                    mode="lines+markers",
                    line=dict(color=SLATE, width=2.5),
                    marker=dict(size=5),
                    hovertemplate="Top %{x}% Customers<br>Revenue Share: %{y:.1f}%<extra></extra>",
                )
            )
            fig_par.update_xaxes(title_text="Top Share of Customers (%)", ticksuffix="%")
            fig_par.update_yaxes(title_text="Cumulative Contribution (%)", ticksuffix="%")
            st.plotly_chart(style_chart(fig_par, "Customer Profit Concentration (Pareto Curve)"), width="stretch")

            render_takeaway(
                f"Profit is highly concentrated: the top <b>20%</b> of customers generate "
                f"<b>{overview['top20_customer_profit_share_pct']:.1f}%</b> of total profit, compared with "
                f"<b>{overview['top20_customer_sales_share_pct']:.1f}%</b> of net revenue."
            )

        col3, col4 = st.columns(2, gap="large")

        with col3:
            mkt_df = markets_bundle["markets"].sort_values("margin_net_pct", ascending=True)
            mkt_colors = [
                CORAL if m < 0 else (TEAL if m >= kpis["profit_margin_net_pct"] else SLATE)
                for m in mkt_df["margin_net_pct"]
            ]
            fig_mkt = go.Figure(
                go.Bar(
                    x=mkt_df["margin_net_pct"],
                    y=mkt_df["Market"],
                    orientation="h",
                    marker_color=mkt_colors,
                    text=mkt_df["margin_net_pct"].map(lambda v: f"{v:.2f}%"),
                    textposition="outside",
                    customdata=mkt_df[["net_sales", "profit"]],
                    hovertemplate=(
                        "<b>%{y}</b><br>Margin: %{x:.2f}%<br>"
                        "Net Sales: $%{customdata[0]:,.0f}<br>Profit: $%{customdata[1]:,.0f}<extra></extra>"
                    ),
                )
            )
            fig_mkt.add_vline(
                x=kpis["profit_margin_net_pct"],
                line_dash="dash",
                line_color=SLATE_MUTED,
            )
            fig_mkt.update_xaxes(
                title_text="Net Profit Margin (%)",
                ticksuffix="%",
                range=[min(0.0, float(mkt_df["margin_net_pct"].min()) - 2), float(mkt_df["margin_net_pct"].max()) + 3.0],
            )
            fig_mkt.update_yaxes(title_text="")
            st.plotly_chart(style_chart(fig_mkt, "Profit Margin by Global Market"), width="stretch")

            top_mkt = mkt_df.iloc[-1]
            low_mkt = mkt_df.iloc[0]
            render_takeaway(
                f"<b>{top_mkt['Market']}</b> leads profitability at <b>{top_mkt['margin_net_pct']:.2f}%</b> margin, "
                f"whereas <b>{low_mkt['Market']}</b> trails at <b>{low_mkt['margin_net_pct']:.2f}%</b> despite "
                f"<b>{fmt_currency(low_mkt['net_sales'])}</b> in net sales."
            )

        with col4:
            reg_df = markets_bundle["regions"].sort_values("margin_net_pct", ascending=True)
            if len(reg_df) > 10:
                reg_focus = pd.concat([reg_df.head(5), reg_df.tail(5)]).drop_duplicates("Order Region")
                reg_title = "Top 5 & Bottom 5 Regions by Net Margin (%)"
            else:
                reg_focus = reg_df
                reg_title = "Regional Profit Margin (%)"

            reg_colors = [
                CORAL if m < 0 else (TEAL if m >= kpis["profit_margin_net_pct"] else SLATE)
                for m in reg_focus["margin_net_pct"]
            ]
            fig_reg = go.Figure(
                go.Bar(
                    x=reg_focus["margin_net_pct"],
                    y=reg_focus["Order Region"],
                    orientation="h",
                    marker_color=reg_colors,
                    text=reg_focus["margin_net_pct"].map(lambda v: f"{v:.2f}%"),
                    textposition="outside",
                    customdata=reg_focus[["Market", "net_sales", "profit"]],
                    hovertemplate=(
                        "<b>%{y}</b> (%{customdata[0]})<br>Margin: %{x:.2f}%<br>"
                        "Net Sales: $%{customdata[1]:,.0f}<br>Profit: $%{customdata[2]:,.0f}<extra></extra>"
                    ),
                )
            )
            fig_reg.update_xaxes(
                title_text="Net Profit Margin (%)",
                ticksuffix="%",
                range=[min(0.0, float(reg_focus["margin_net_pct"].min()) - 2), float(reg_focus["margin_net_pct"].max()) + 3.2],
            )
            fig_reg.update_yaxes(title_text="")
            st.plotly_chart(style_chart(fig_reg, reg_title), width="stretch")

            best_reg = reg_df.iloc[-1]
            worst_reg = reg_df.iloc[0]
            render_takeaway(
                f"<b>{best_reg['Order Region']}</b> ({best_reg['margin_net_pct']:.2f}%) outperforms "
                f"<b>{worst_reg['Order Region']}</b> ({worst_reg['margin_net_pct']:.2f}%) by "
                f"<b>{best_reg['margin_net_pct'] - worst_reg['margin_net_pct']:.2f} percentage points</b>."
            )

        with st.expander("View Market, Shipping Mode & Loss-Making Country Details"):
            t1, t2 = st.columns(2, gap="large")
            with t1:
                st.markdown("**Shipping Mode Reliability vs. Margin**")
                st.dataframe(
                    overview["shipping_modes"][
                        ["Shipping Mode", "orders", "net_sales", "profit", "margin_net_pct", "late_delivery_rate_pct"]
                    ],
                    width="stretch",
                    hide_index=True,
                    column_config={
                        "orders": st.column_config.NumberColumn("Orders", format="%,d"),
                        "net_sales": st.column_config.NumberColumn("Net Sales", format="$%,.0f"),
                        "profit": st.column_config.NumberColumn("Profit", format="$%,.0f"),
                        "margin_net_pct": st.column_config.NumberColumn("Margin", format="%.2f%%"),
                        "late_delivery_rate_pct": st.column_config.NumberColumn("Late Delivery", format="%.1f%%"),
                    },
                )
            with t2:
                st.markdown("**Loss-Making Countries (Profit < $0)**")
                loss_ctry = markets_bundle["loss_making_countries"]
                if loss_ctry.empty:
                    st.success("No loss-making countries in the current selection.")
                else:
                    st.dataframe(
                        loss_ctry[["Order Country", "Market", "orders", "net_sales", "profit", "margin_net_pct"]],
                        width="stretch",
                        hide_index=True,
                        column_config={
                            "orders": st.column_config.NumberColumn("Orders", format="%,d"),
                            "net_sales": st.column_config.NumberColumn("Net Sales", format="$%,.0f"),
                            "profit": st.column_config.NumberColumn("Profit", format="$%,.2f"),
                            "margin_net_pct": st.column_config.NumberColumn("Margin", format="%.2f%%"),
                        },
                    )

    # =======================================================================
    # TAB 2: Customer Value
    # =======================================================================
    with tab2:
        cust_bundle = customer_contribution_analysis(fdf)
        tiers_df = cust_bundle["value_tiers"]
        segs_df = cust_bundle["segments"]

        col1, col2 = st.columns(2, gap="large")

        with col1:
            tier_colors = [
                TEAL if t == "High-Value" else (SLATE if t == "Mid-Tier" else CORAL)
                for t in tiers_df["value_tier"]
            ]
            fig_tier = go.Figure(
                go.Bar(
                    x=tiers_df["value_tier"],
                    y=tiers_df["profit"] / 1e6,
                    marker_color=tier_colors,
                    text=tiers_df["profit"].map(fmt_currency),
                    textposition="outside",
                    customdata=tiers_df[["customers", "net_sales", "margin_net_pct"]],
                    hovertemplate=(
                        "<b>%{x}</b><br>Total Profit: $%{y:.2f}M<br>"
                        "Customers: %{customdata[0]:,}<br>"
                        "Net Sales: $%{customdata[1]:,.0f}<br>Margin: %{customdata[2]:.2f}%<extra></extra>"
                    ),
                )
            )
            fig_tier.update_xaxes(title_text="Customer Value Tier")
            fig_tier.update_yaxes(
                title_text="Total Profit ($ Millions)",
                range=[min(0.0, float((tiers_df["profit"] / 1e6).min()) - 0.6), float((tiers_df["profit"] / 1e6).max()) + 0.7],
            )
            st.plotly_chart(style_chart(fig_tier, "Total Profit Contribution by Customer Value Tier"), width="stretch")

            hv = tiers_df[tiers_df["value_tier"] == "High-Value"]
            hv_profit = fmt_currency(float(hv["profit"].iloc[0])) if not hv.empty else "$0"
            hv_cust = int(hv["customers"].iloc[0]) if not hv.empty else 0
            render_takeaway(
                f"<b>{hv_cust:,} High-Value customers</b> generate <b>{hv_profit}</b> in profit, while "
                f"<b>{cust_bundle['loss_making_customer_count']:,} loss-making accounts</b> erode "
                f"<b>{fmt_currency(abs(cust_bundle['loss_making_customer_total_loss']))}</b>."
            )

        with col2:
            fig_seg = go.Figure()
            fig_seg.add_trace(
                go.Bar(
                    x=segs_df["Customer Segment"],
                    y=segs_df["net_sales"] / 1e6,
                    name="Net Revenue ($M)",
                    marker_color=SLATE,
                    hovertemplate="%{x}<br>Net Revenue: $%{y:.2f}M<extra></extra>",
                )
            )
            fig_seg.add_trace(
                go.Bar(
                    x=segs_df["Customer Segment"],
                    y=segs_df["profit"] / 1e6,
                    name="Profit ($M)",
                    marker_color=TEAL,
                    text=segs_df["margin_net_pct"].map(lambda m: f"{m:.1f}% margin"),
                    textposition="outside",
                    hovertemplate="%{x}<br>Profit: $%{y:.2f}M<extra></extra>",
                )
            )
            fig_seg.update_layout(barmode="group")
            fig_seg.update_xaxes(title_text="Customer Segment")
            fig_seg.update_yaxes(title_text="USD ($ Millions)")
            st.plotly_chart(style_chart(fig_seg, "Revenue & Profit by Customer Segment"), width="stretch")

            top_seg = segs_df.sort_values("profit", ascending=False).iloc[0]
            render_takeaway(
                f"The <b>{top_seg['Customer Segment']}</b> segment drives the largest profit pool "
                f"(<b>{fmt_currency(top_seg['profit'])}</b> at a <b>{top_seg['margin_net_pct']:.2f}%</b> margin), "
                f"though margins stay tightly clustered across all three segments."
            )

        col3, col4 = st.columns(2, gap="large")

        with col3:
            top10 = cust_bundle["top_10_customers"].copy()
            top10["label"] = top10["Customer Full Name"] + " (#" + top10["Customer Id"].astype(str) + ")"
            top10 = top10.sort_values("profit", ascending=True)
            fig_top = go.Figure(
                go.Bar(
                    x=top10["profit"],
                    y=top10["label"],
                    orientation="h",
                    marker_color=TEAL,
                    text=top10["profit"].map(lambda v: f"${v:,.0f}"),
                    textposition="outside",
                    customdata=top10[["Customer Segment", "orders", "net_sales"]],
                    hovertemplate=(
                        "<b>%{y}</b> (%{customdata[0]})<br>Profit: $%{x:,.2f}<br>"
                        "Orders: %{customdata[1]}<br>Net Sales: $%{customdata[2]:,.0f}<extra></extra>"
                    ),
                )
            )
            fig_top.update_xaxes(title_text="Total Profit ($)", range=[0, float(top10["profit"].max()) * 1.18])
            fig_top.update_yaxes(title_text="")
            st.plotly_chart(style_chart(fig_top, "Top 10 Customers by Total Profit"), width="stretch")

            leader = top10.iloc[-1]
            render_takeaway(
                f"Top customer <b>{leader['Customer Full Name']}</b> (#{leader['Customer Id']}) delivered "
                f"<b>${leader['profit']:,.2f}</b> in profit across <b>{leader['orders']}</b> repeat orders "
                f"(<b>{leader['margin_net_pct']:.1f}%</b> margin)."
            )

        with col4:
            bot10 = cust_bundle["bottom_10_customers"].copy()
            bot10["label"] = bot10["Customer Full Name"] + " (#" + bot10["Customer Id"].astype(str) + ")"
            bot10 = bot10.sort_values("profit", ascending=False)
            fig_bot = go.Figure(
                go.Bar(
                    x=bot10["profit"],
                    y=bot10["label"],
                    orientation="h",
                    marker_color=CORAL,
                    text=bot10["profit"].map(lambda v: f"-${abs(v):,.0f}" if v < 0 else f"${v:,.0f}"),
                    textposition="outside",
                    customdata=bot10[["Customer Segment", "orders", "net_sales"]],
                    hovertemplate=(
                        "<b>%{y}</b> (%{customdata[0]})<br>Profit: $%{x:,.2f}<br>"
                        "Orders: %{customdata[1]}<br>Net Sales: $%{customdata[2]:,.0f}<extra></extra>"
                    ),
                )
            )
            min_p = float(bot10["profit"].min())
            fig_bot.update_xaxes(title_text="Total Profit / Loss ($)", range=[min_p * 1.22 if min_p < 0 else 0, max(100.0, float(bot10["profit"].max()) * 1.15)])
            fig_bot.update_yaxes(title_text="")
            st.plotly_chart(style_chart(fig_bot, "Bottom 10 Customers (Highest Net Losses)"), width="stretch")

            worst_c = bot10.iloc[-1]
            render_takeaway(
                f"Most bottom-10 losses stem from single high-ticket orders—led by <b>{worst_c['Customer Full Name']}</b> "
                f"(#{worst_c['Customer Id']}) at <b>{fmt_currency(worst_c['profit'])}</b>."
            )

    # =======================================================================
    # TAB 3: Product & Category
    # =======================================================================
    with tab3:
        pc_bundle = product_category_analysis(fdf)
        cat_df = pc_bundle["categories"]
        prod_df = pc_bundle["products"]
        cat_mkt = pc_bundle["category_market"]

        col1, col2 = st.columns(2, gap="large")

        with col1:
            avg_m = kpis["profit_margin_net_pct"]
            prod_plot = prod_df.copy()
            prod_plot["Health"] = prod_plot["margin_net_pct"].map(
                lambda m: "Loss-Making (<0%)" if m < 0 else ("Above Avg Margin" if m >= avg_m else "Below Avg Margin")
            )
            fig_scat = px.scatter(
                prod_plot,
                x="net_sales",
                y="margin_net_pct",
                color="Health",
                color_discrete_map={
                    "Above Avg Margin": TEAL,
                    "Below Avg Margin": SLATE,
                    "Loss-Making (<0%)": CORAL,
                },
                hover_name="Product Name",
                hover_data={
                    "Category Name": True,
                    "net_sales": ":$,.0f",
                    "profit": ":$,.0f",
                    "margin_net_pct": ":.2f",
                    "Health": False,
                },
                opacity=0.85,
            )
            fig_scat.update_traces(marker=dict(size=10))
            fig_scat.add_hline(y=avg_m, line_dash="dash", line_color=SLATE_MUTED)
            fig_scat.add_hline(y=0, line_color=CORAL, line_width=1.2)
            fig_scat.update_xaxes(title_text="Net Revenue ($, log scale)", type="log")
            fig_scat.update_yaxes(title_text="Net Profit Margin (%)", ticksuffix="%")
            st.plotly_chart(style_chart(fig_scat, "Product Revenue vs. Profit Margin"), width="stretch")

            n_loss_p = len(pc_bundle["loss_making_products"])
            n_hr_lm = len(pc_bundle["high_rev_low_margin_products"])
            render_takeaway(
                f"Out of <b>{len(prod_df)}</b> products, <b>{n_loss_p}</b> lose money overall and "
                f"<b>{n_hr_lm}</b> generate high revenue but deliver below-average margins."
            )

        with col2:
            cat_sorted = cat_df.sort_values("margin_net_pct", ascending=True)
            if len(cat_sorted) > 16:
                cat_focus = pd.concat([cat_sorted.head(8), cat_sorted.tail(8)]).drop_duplicates("Category Name")
                cat_title = "Top 8 & Bottom 8 Categories by Margin (%)"
            else:
                cat_focus = cat_sorted
                cat_title = "Category Net Margin (%)"

            cat_colors = [
                CORAL if m < 5.0 else (TEAL if m >= avg_m else SLATE)
                for m in cat_focus["margin_net_pct"]
            ]
            fig_cat = go.Figure(
                go.Bar(
                    x=cat_focus["margin_net_pct"],
                    y=cat_focus["Category Name"],
                    orientation="h",
                    marker_color=cat_colors,
                    text=cat_focus["margin_net_pct"].map(lambda v: f"{v:.1f}%"),
                    textposition="outside",
                    customdata=cat_focus[["net_sales", "profit", "orders"]],
                    hovertemplate=(
                        "<b>%{y}</b><br>Margin: %{x:.2f}%<br>"
                        "Net Sales: $%{customdata[0]:,.0f}<br>Profit: $%{customdata[1]:,.0f}<extra></extra>"
                    ),
                )
            )
            fig_cat.update_xaxes(
                title_text="Net Profit Margin (%)",
                ticksuffix="%",
                range=[min(0.0, float(cat_focus["margin_net_pct"].min()) - 2), float(cat_focus["margin_net_pct"].max()) + 3.5],
            )
            fig_cat.update_yaxes(title_text="")
            st.plotly_chart(style_chart(fig_cat, cat_title), width="stretch")

            weakest_cat = cat_sorted.iloc[0]
            strongest_cat = cat_sorted.iloc[-1]
            render_takeaway(
                f"<b>{strongest_cat['Category Name']}</b> leads at <b>{strongest_cat['margin_net_pct']:.2f}%</b> margin, "
                f"while <b>{weakest_cat['Category Name']}</b> earns just <b>{weakest_cat['margin_net_pct']:.2f}%</b>."
            )

        # Row 2: Single Clean Heatmap + Flagged Watchlist
        top_cats = cat_df.head(15)["Category Name"].tolist()
        heat_src = cat_mkt[cat_mkt["Category Name"].isin(top_cats)]
        if not heat_src.empty:
            pivot_m = heat_src.pivot(index="Category Name", columns="Market", values="margin_net_pct")
            fig_heat = px.imshow(
                pivot_m,
                text_auto=".1f",
                aspect="auto",
                color_continuous_scale=[CORAL, "#F8FAFC", TEAL],
                color_continuous_midpoint=avg_m,
                labels=dict(color="Margin %"),
            )
            st.plotly_chart(
                style_chart(fig_heat, "Net Margin (%) Across Top 15 Categories & Global Markets", height=440),
                width="stretch",
            )
            render_takeaway(
                "Teal cells indicate category-market pairs beating the portfolio average margin, while white and coral "
                "cells highlight regional pockets where freight or discounting compresses profitability."
            )

        with st.expander("View Flagged Products Watchlist (Loss-Making & Low-Margin Leaders)"):
            watch = prod_df[
                prod_df["performance_flag"].isin(["Loss-Making", "High-Rev / Low-Margin", "Low-Margin Watch"])
            ].sort_values("margin_net_pct")
            st.dataframe(
                watch[
                    ["Product Name", "Category Name", "orders", "net_sales", "profit", "margin_net_pct", "performance_flag"]
                ].rename(
                    columns={
                        "orders": "Orders",
                        "net_sales": "Net Sales",
                        "profit": "Profit",
                        "margin_net_pct": "Margin %",
                        "performance_flag": "Status Flag",
                    }
                ),
                width="stretch",
                hide_index=True,
                column_config={
                    "Net Sales": st.column_config.NumberColumn(format="$%,.0f"),
                    "Profit": st.column_config.NumberColumn(format="$%,.2f"),
                    "Margin %": st.column_config.NumberColumn(format="%.2f%%"),
                },
            )

    # =======================================================================
    # TAB 4: Discount Impact & Simulator
    # =======================================================================
    with tab4:
        disc_bundle = discount_impact_diagnostics(fdf)
        curve_df = disc_bundle["rate_curve"]
        cohort_df = disc_bundle["cohort_comparison"]

        col1, col2 = st.columns(2, gap="large")

        with col1:
            fig_curve = go.Figure()
            fig_curve.add_trace(
                go.Scatter(
                    x=curve_df["discount_rate_pct"],
                    y=curve_df["margin_net_pct"],
                    name="Net Margin (%)",
                    mode="lines+markers",
                    line=dict(color=SLATE, width=3),
                    marker=dict(size=7),
                    hovertemplate="Discount: %{x:.0f}%<br>Net Margin: %{y:.2f}%<extra></extra>",
                )
            )
            fig_curve.add_trace(
                go.Scatter(
                    x=curve_df["discount_rate_pct"],
                    y=curve_df["margin_gross_pct"],
                    name="Gross Margin (% of List Price)",
                    mode="lines+markers",
                    line=dict(color=TEAL, width=2.5, dash="dot"),
                    marker=dict(size=6),
                    hovertemplate="Discount: %{x:.0f}%<br>Gross Margin: %{y:.2f}%<extra></extra>",
                )
            )
            if disc_bundle["erosion_threshold_rate_pct"] > 0:
                fig_curve.add_vline(
                    x=disc_bundle["erosion_threshold_rate_pct"],
                    line_dash="dash",
                    line_color=CORAL,
                    annotation_text=f"Erosion Threshold ({disc_bundle['erosion_threshold_rate_pct']:.0f}%)",
                    annotation_font_color=CORAL,
                )
            fig_curve.update_xaxes(title_text="Discount Rate (%)", ticksuffix="%")
            fig_curve.update_yaxes(title_text="Profit Margin (%)", ticksuffix="%")
            st.plotly_chart(style_chart(fig_curve, "Profit Margin Curve Across Discount Rates"), width="stretch")

            render_takeaway(
                f"Margins erode steadily past the <b>{disc_bundle['erosion_threshold_rate_pct']:.0f}% discount threshold</b> "
                f"and hit their lowest point at <b>{disc_bundle['worst_margin_rate_pct']:.0f}% discount</b> "
                f"(<b>{disc_bundle['worst_margin_net_pct']:.2f}%</b> net margin)."
            )

        with col2:
            bar_colors = [
                CORAL if r >= max(12.0, disc_bundle["erosion_threshold_rate_pct"]) else SLATE
                for r in curve_df["discount_rate_pct"]
            ]
            fig_loss = go.Figure(
                go.Bar(
                    x=curve_df["discount_rate_pct"],
                    y=curve_df["loss_rate_pct"],
                    marker_color=bar_colors,
                    hovertemplate="Discount: %{x:.0f}%<br>Loss-Making Orders: %{y:.2f}%<extra></extra>",
                )
            )
            fig_loss.update_xaxes(title_text="Discount Rate (%)", ticksuffix="%")
            fig_loss.update_yaxes(title_text="Share of Loss-Making Orders (%)", ticksuffix="%")
            st.plotly_chart(style_chart(fig_loss, "Share of Orders Losing Money by Discount Rate"), width="stretch")

            peak_loss_row = curve_df.loc[curve_df["loss_rate_pct"].idxmax()]
            render_takeaway(
                f"Nearly <b>1 in 5 orders ({peak_loss_row['loss_rate_pct']:.1f}%)</b> lose money when discounts reach "
                f"<b>{peak_loss_row['discount_rate_pct']:.0f}%</b>."
            )

        # Row 2: Cohort Comparison + Interactive What-If Simulator
        col3, col4 = st.columns([1, 1.35], gap="large")

        with col3:
            coh_colors = [TEAL if not d else SLATE for d in cohort_df["Is_Discounted"]]
            fig_coh = go.Figure(
                go.Bar(
                    x=cohort_df["cohort"],
                    y=cohort_df["margin_net_pct"],
                    marker_color=coh_colors,
                    text=cohort_df["margin_net_pct"].map(lambda v: f"{v:.2f}%"),
                    textposition="outside",
                    customdata=cohort_df[["orders", "profit"]],
                    hovertemplate="%{x}<br>Net Margin: %{y:.2f}%<br>Orders: %{customdata[0]:,}<br>Profit: $%{customdata[1]:,.0f}<extra></extra>",
                )
            )
            fig_coh.update_xaxes(title_text="")
            fig_coh.update_yaxes(
                title_text="Net Profit Margin (%)",
                ticksuffix="%",
                range=[0, max(16.0, float(cohort_df["margin_net_pct"].max()) + 3.0)],
            )
            st.plotly_chart(style_chart(fig_coh, "No-Discount vs. Discounted Orders", height=350), width="stretch")

            render_takeaway(
                f"Orders sold at full price earn <b>{disc_bundle['baseline_no_discount_margin_pct']:.2f}%</b> margin "
                f"versus <b>{kpis['discounted_margin_pct']:.2f}%</b> for discounted orders."
            )

        with col4:
            st.markdown("#### Interactive What-If Discount Simulator")
            st.caption("Test how capping or adjusting discount rates impacts revenue, profit, and discount savings.")

            s_col1, s_col2, s_col3 = st.columns(3)
            with s_col1:
                sim_mode_label = st.selectbox(
                    "Policy Rule",
                    options=["Cap Maximum Discount", "Set Uniform Discount", "Shift All Discounts (+/- pp)"],
                )
            mode_map = {
                "Cap Maximum Discount": "cap",
                "Set Uniform Discount": "uniform",
                "Shift All Discounts (+/- pp)": "shift",
            }
            sim_mode = mode_map[sim_mode_label]

            with s_col2:
                if sim_mode == "shift":
                    sim_rate_pct = float(st.slider("Rate Change (pp)", min_value=-15, max_value=15, value=-5, step=1))
                else:
                    sim_rate_pct = float(st.slider("Target / Cap Rate (%)", min_value=0, max_value=25, value=12, step=1))

            with s_col3:
                elasticity = float(
                    st.slider(
                        "Demand Sensitivity",
                        min_value=0.0,
                        max_value=0.50,
                        value=0.10,
                        step=0.05,
                        help="0.00 assumes order volume stays fixed; 0.10 assumes a 10 pp discount cut trims volume by 1%.",
                    )
                )

            sim = simulate_discount_scenario(
                fdf,
                mode=sim_mode,
                rate_pct=sim_rate_pct,
                demand_elasticity=elasticity,
            )

            m1, m2, m3, m4 = st.columns(4)
            render_kpi_card(
                m1,
                "Projected Revenue",
                fmt_currency(sim["projected_net_sales"]),
                f"{fmt_currency(sim['projected_net_sales'] - sim['baseline_net_sales'])} vs. actual",
                bg_color="#F0F9FF",
                accent_color="#0284C7",
            )
            render_kpi_card(
                m2,
                "Projected Profit",
                fmt_currency(sim["projected_profit"]),
                f"{fmt_currency(sim['profit_delta'])} change",
                tone="teal" if sim["profit_delta"] >= 0 else "coral",
                bg_color="#ECFDF5" if sim["profit_delta"] >= 0 else "#FFF1F2",
                accent_color="#059669" if sim["profit_delta"] >= 0 else "#E11D48",
            )
            render_kpi_card(
                m3,
                "Projected Margin",
                f"{sim['projected_margin_pct']:.2f}%",
                f"{sim['margin_delta_bps']:+.0f} bps vs. actual",
                tone="teal" if sim["margin_delta_bps"] >= 0 else "coral",
                bg_color="#F0FDFA" if sim["margin_delta_bps"] >= 0 else "#FFF1F2",
                accent_color="#0D9488" if sim["margin_delta_bps"] >= 0 else "#E11D48",
            )
            render_kpi_card(
                m4,
                "Discount Savings",
                fmt_currency(sim["discount_savings"]),
                f"New spend: {fmt_currency(sim['projected_discount'])}",
                bg_color="#F8FAFC",
                accent_color="#475569",
            )

            fig_sim = go.Figure()
            metrics = ["Net Revenue", "Total Profit", "Discount Spend"]
            fig_sim.add_trace(
                go.Bar(
                    x=metrics,
                    y=[sim["baseline_net_sales"] / 1e6, sim["baseline_profit"] / 1e6, sim["baseline_discount"] / 1e6],
                    name="Actual Baseline ($M)",
                    marker_color=SLATE,
                )
            )
            fig_sim.add_trace(
                go.Bar(
                    x=metrics,
                    y=[sim["projected_net_sales"] / 1e6, sim["projected_profit"] / 1e6, sim["projected_discount"] / 1e6],
                    name="Simulated Policy ($M)",
                    marker_color=TEAL,
                )
            )
            fig_sim.update_layout(barmode="group")
            fig_sim.update_yaxes(title_text="USD ($ Millions)")
            st.plotly_chart(style_chart(fig_sim, "Baseline vs. Simulated Financial Impact", height=255), width="stretch")

            direction = "add" if sim["profit_delta"] >= 0 else "reduce"
            render_takeaway(
                f"Under this policy, total profit would <b>{direction} by {fmt_currency(abs(sim['profit_delta']))}</b>, "
                f"moving net margin from <b>{sim['baseline_margin_pct']:.2f}%</b> to <b>{sim['projected_margin_pct']:.2f}%</b>."
            )


if __name__ == "__main__":
    main()

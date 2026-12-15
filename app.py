"""
APL Logistics / KWE Group — Supply Chain Customer, Product & Profitability Dashboard.
Run with: streamlit run app.py
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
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
# Page Configuration & Executive Styling
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="APL Logistics | Supply Chain Profitability Analytics",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

PALETTE = {
    "navy": "#0F2942",
    "teal": "#0E7C7B",
    "emerald": "#1B998B",
    "amber": "#E09F3E",
    "coral": "#D1495B",
    "slate": "#4A5568",
    "light_bg": "#F4F7FA",
}

FLAG_COLORS = {
    "High-Margin Star": "#1B998B",
    "Core Performer": "#2B6CB0",
    "High-Rev / Low-Margin": "#E09F3E",
    "Low-Margin Watch": "#DD6B20",
    "Loss-Making": "#D1495B",
}

st.markdown(
    """
    <style>
    .main .block-container {
        padding-top: 1.4rem;
        padding-bottom: 2.5rem;
        max-width: 1450px;
    }
    .hero-banner {
        background: linear-gradient(135deg, #0F2942 0%, #163E63 60%, #0E7C7B 100%);
        color: #FFFFFF;
        padding: 1.35rem 1.75rem;
        border-radius: 12px;
        margin-bottom: 1.15rem;
        box-shadow: 0 4px 16px rgba(15, 41, 66, 0.14);
    }
    .hero-banner h1 {
        margin: 0;
        font-size: 1.65rem;
        font-weight: 700;
        letter-spacing: -0.01em;
        color: #FFFFFF;
    }
    .hero-banner p {
        margin: 0.35rem 0 0 0;
        font-size: 0.94rem;
        color: #D9E6F2;
    }
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-left: 4px solid #0E7C7B;
        padding: 0.75rem 0.95rem;
        border-radius: 8px;
        box-shadow: 0 1px 4px rgba(15, 41, 66, 0.05);
    }
    .insight-box {
        background-color: #F4F7FA;
        border-left: 4px solid #0F2942;
        padding: 0.85rem 1.05rem;
        border-radius: 6px;
        margin: 0.6rem 0 1rem 0;
        font-size: 0.92rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner="Loading and validating supply chain dataset...")
def get_dataset() -> pd.DataFrame:
    """Load cleaned dataset once and cache across interactions."""
    return load_cleaned_dataset()


def fmt_currency(val: float) -> str:
    if abs(val) >= 1_000_000:
        return f"${val / 1_000_000:,.2f}M"
    if abs(val) >= 1_000:
        return f"${val:,.0f}"
    return f"${val:,.2f}"


def style_plotly(fig: go.Figure, height: int = 420) -> go.Figure:
    fig.update_layout(
        height=height,
        template="plotly_white",
        margin=dict(l=20, r=20, t=48, b=24),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        font=dict(family="Inter, Segoe UI, sans-serif", size=12, color="#1A202C"),
    )
    return fig


def main() -> None:
    df = get_dataset()

    st.markdown(
        """
        <div class="hero-banner">
            <h1>Supply Chain Profitability &amp; Commercial Intelligence</h1>
            <p>APL Logistics / KWE Group Operations &mdash; Customer Value, Product Margin, Regional Yield &amp; Discount Erosion Diagnostics</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # -----------------------------------------------------------------------
    # Sidebar Global Filters
    # -----------------------------------------------------------------------
    with st.sidebar:
        st.header("Global Analytical Filters")
        st.caption("Slice all KPIs, diagnostics, and simulations in real time.")

        all_segments = sorted(df["Customer Segment"].unique().tolist())
        selected_segments = st.multiselect(
            "Customer Segment",
            options=all_segments,
            default=all_segments,
        )

        all_markets = sorted(df["Market"].unique().tolist())
        selected_markets = st.multiselect(
            "Market",
            options=all_markets,
            default=all_markets,
        )

        available_regions = sorted(
            df[df["Market"].isin(selected_markets)]["Order Region"].unique().tolist()
            if selected_markets
            else df["Order Region"].unique().tolist()
        )
        selected_regions = st.multiselect(
            "Order Region",
            options=available_regions,
            default=available_regions,
        )

        all_categories = sorted(df["Category Name"].unique().tolist())
        selected_categories = st.multiselect(
            "Category Name",
            options=all_categories,
            default=all_categories,
        )

        available_products = sorted(
            df[df["Category Name"].isin(selected_categories)]["Product Name"].unique().tolist()
            if selected_categories
            else df["Product Name"].unique().tolist()
        )
        selected_products = st.multiselect(
            "Product Name (optional narrow-down)",
            options=available_products,
            default=[],
            help="Leave empty to include all products in the selected categories.",
        )

        disc_min_pct = int(round(float(df["Discount_Rate"].min()) * 100))
        disc_max_pct = int(round(float(df["Discount_Rate"].max()) * 100))
        selected_disc_range = st.slider(
            "Order Item Discount Rate (%)",
            min_value=disc_min_pct,
            max_value=disc_max_pct,
            value=(disc_min_pct, disc_max_pct),
            step=1,
        )

        exclude_canceled = st.checkbox(
            "Exclude Canceled & Suspected Fraud Orders",
            value=False,
            help="Removes 7,754 orders marked CANCELED or SUSPECTED_FRAUD for realized fulfillment sensitivity.",
        )

    # Apply filters
    mask = pd.Series(True, index=df.index)
    if selected_segments:
        mask &= df["Customer Segment"].isin(selected_segments)
    else:
        mask &= False

    if selected_markets:
        mask &= df["Market"].isin(selected_markets)
    else:
        mask &= False

    if selected_regions:
        mask &= df["Order Region"].isin(selected_regions)
    else:
        mask &= False

    if selected_categories:
        mask &= df["Category Name"].isin(selected_categories)
    else:
        mask &= False

    if selected_products:
        mask &= df["Product Name"].isin(selected_products)

    disc_low = selected_disc_range[0] / 100.0 - 1e-6
    disc_high = selected_disc_range[1] / 100.0 + 1e-6
    mask &= (df["Discount_Rate"] >= disc_low) & (df["Discount_Rate"] <= disc_high)

    if exclude_canceled:
        mask &= ~df["Is_Canceled_Or_Fraud"]

    fdf = df[mask].copy()

    with st.sidebar:
        st.divider()
        pct_rows = (len(fdf) / len(df) * 100.0) if len(df) else 0.0
        st.metric(
            "Filtered Orders",
            f"{len(fdf):,}",
            delta=f"{pct_rows:.1f}% of {len(df):,} total",
            delta_color="off",
        )

    if fdf.empty:
        st.warning("No records match the current filter selection. Please widen at least one sidebar filter.")
        return

    # -----------------------------------------------------------------------
    # Compute Core KPIs
    # -----------------------------------------------------------------------
    kpis = compute_core_kpis(fdf)

    k1, k2, k3, k4, k5, k6 = st.columns(6)
    k1.metric(
        "Total Net Revenue",
        fmt_currency(kpis["total_net_revenue"]),
        delta=f"Gross: {fmt_currency(kpis['total_gross_revenue'])}",
        delta_color="off",
    )
    k2.metric(
        "Total Profit",
        fmt_currency(kpis["total_profit"]),
        delta=f"Loss Orders: {kpis['loss_order_rate_pct']:.1f}%",
        delta_color="inverse",
    )
    k3.metric(
        "Net Profit Margin",
        f"{kpis['profit_margin_net_pct']:.2f}%",
        delta=f"Gross Margin: {kpis['profit_margin_gross_pct']:.2f}%",
        delta_color="off",
    )
    k4.metric(
        "Customer Value Index",
        f"${kpis['customer_value_index']:,.2f}",
        delta=f"{kpis['unique_customers']:,} customers",
        delta_color="off",
    )
    k5.metric(
        "Avg Category Margin",
        f"{kpis['avg_category_margin_pct']:.2f}%",
        delta=f"Median: {kpis['median_category_margin_pct']:.2f}%",
        delta_color="off",
    )
    k6.metric(
        "Discount Impact Ratio",
        f"-{kpis['discount_impact_ratio_pct']:.2f} pp",
        delta=f"Discounts: {fmt_currency(kpis['total_discount'])}",
        delta_color="inverse",
    )

    st.markdown("")

    # -----------------------------------------------------------------------
    # 4 Core Dashboard Modules
    # -----------------------------------------------------------------------
    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "📈 Revenue & Profit Overview",
            "👥 Customer Value Dashboard",
            "📦 Product & Category Performance",
            "💸 Discount Impact Analyzer",
        ]
    )

    # =======================================================================
    # TAB 1: Revenue & Profit Overview
    # =======================================================================
    with tab1:
        overview = revenue_profit_overview(fdf)
        markets_bundle = market_regional_analysis(fdf)

        st.markdown(
            f"""
            <div class="insight-box">
                <strong>Executive Snapshot:</strong> Across <b>{kpis['total_orders']:,}</b> orders,
                net revenue reached <b>${kpis['total_net_revenue']:,.2f}</b> with <b>${kpis['total_profit']:,.2f}</b> in profit
                (<b>{kpis['profit_margin_net_pct']:.2f}%</b> net margin). Profit concentration is steep: the top 20% of customers
                account for <b>{overview['top20_customer_profit_share_pct']:.1f}%</b> of aggregate profit vs.
                <b>{overview['top20_customer_sales_share_pct']:.1f}%</b> of net revenue, while late-delivery risk affects
                <b>{kpis['late_delivery_rate_pct']:.1f}%</b> of shipments.
            </div>
            """,
            unsafe_allow_html=True,
        )

        col_l, col_r = st.columns(2)

        with col_l:
            st.subheader("Revenue, Profit & Margin Trend Across Discount Tiers")
            tier_df = overview["discount_tiers"]
            fig_tier = make_subplots(specs=[[{"secondary_y": True}]])
            fig_tier.add_trace(
                go.Bar(
                    x=tier_df["Discount_Tier"],
                    y=tier_df["net_sales"],
                    name="Net Sales ($)",
                    marker_color=PALETTE["navy"],
                    opacity=0.85,
                ),
                secondary_y=False,
            )
            fig_tier.add_trace(
                go.Bar(
                    x=tier_df["Discount_Tier"],
                    y=tier_df["profit"],
                    name="Total Profit ($)",
                    marker_color=PALETTE["emerald"],
                ),
                secondary_y=False,
            )
            fig_tier.add_trace(
                go.Scatter(
                    x=tier_df["Discount_Tier"],
                    y=tier_df["margin_net_pct"],
                    name="Net Margin (%)",
                    mode="lines+markers",
                    line=dict(color=PALETTE["amber"], width=3),
                    marker=dict(size=8),
                ),
                secondary_y=True,
            )
            fig_tier.add_trace(
                go.Scatter(
                    x=tier_df["Discount_Tier"],
                    y=tier_df["margin_gross_pct"],
                    name="Gross Margin (%)",
                    mode="lines+markers",
                    line=dict(color=PALETTE["coral"], width=2.5, dash="dot"),
                    marker=dict(size=7),
                ),
                secondary_y=True,
            )
            fig_tier.update_yaxes(title_text="USD ($)", secondary_y=False)
            fig_tier.update_yaxes(title_text="Margin (%)", secondary_y=True)
            fig_tier.update_layout(barmode="group")
            st.plotly_chart(style_plotly(fig_tier, 410), width="stretch")

        with col_r:
            st.subheader("Profit Concentration (Customer Pareto Deciles)")
            pareto_df = overview["customer_pareto"]
            fig_par = go.Figure()
            fig_par.add_trace(
                go.Scatter(
                    x=pareto_df["customer_pct"],
                    y=pareto_df["cum_profit_share_pct"],
                    name="Cumulative Profit Share (%)",
                    mode="lines+markers",
                    line=dict(color=PALETTE["emerald"], width=3),
                    fill="tozeroy",
                    fillcolor="rgba(27, 153, 139, 0.12)",
                )
            )
            fig_par.add_trace(
                go.Scatter(
                    x=pareto_df["customer_pct"],
                    y=pareto_df["cum_sales_share_pct"],
                    name="Cumulative Net Sales Share (%)",
                    mode="lines+markers",
                    line=dict(color=PALETTE["navy"], width=2.5),
                )
            )
            fig_par.add_trace(
                go.Scatter(
                    x=[0, 100],
                    y=[0, 100],
                    name="Uniform Equality Line",
                    mode="lines",
                    line=dict(color="#A0AEC0", dash="dash"),
                )
            )
            fig_par.update_xaxes(title_text="Top Customer Percentile (%)", ticksuffix="%")
            fig_par.update_yaxes(title_text="Cumulative Share (%)", ticksuffix="%")
            st.plotly_chart(style_plotly(fig_par, 410), width="stretch")

        col_m1, col_m2 = st.columns([1.25, 1])

        with col_m1:
            st.subheader("Regional Profit vs. Net Sales & Margin Efficiency")
            reg_df = markets_bundle["regions"]
            fig_reg = px.scatter(
                reg_df,
                x="net_sales",
                y="margin_net_pct",
                size="orders",
                color="Market",
                hover_name="Order Region",
                hover_data={
                    "net_sales": ":$,.0f",
                    "profit": ":$,.0f",
                    "margin_net_pct": ":.2f",
                    "late_delivery_rate_pct": ":.1f",
                    "orders": ":,",
                },
                size_max=42,
            )
            fig_reg.add_hline(
                y=kpis["profit_margin_net_pct"],
                line_dash="dash",
                line_color=PALETTE["coral"],
                annotation_text=f"Portfolio Avg: {kpis['profit_margin_net_pct']:.2f}%",
            )
            fig_reg.update_xaxes(title_text="Net Sales ($)")
            fig_reg.update_yaxes(title_text="Net Profit Margin (%)", ticksuffix="%")
            st.plotly_chart(style_plotly(fig_reg, 420), width="stretch")

        with col_m2:
            st.subheader("Market Performance Summary")
            mkt_df = markets_bundle["markets"].copy()
            fig_mkt = go.Figure()
            fig_mkt.add_trace(
                go.Bar(
                    x=mkt_df["Market"],
                    y=mkt_df["net_sales"] / 1e6,
                    name="Net Sales ($M)",
                    marker_color=PALETTE["navy"],
                )
            )
            fig_mkt.add_trace(
                go.Bar(
                    x=mkt_df["Market"],
                    y=mkt_df["profit"] / 1e6,
                    name="Profit ($M)",
                    marker_color=PALETTE["emerald"],
                )
            )
            fig_mkt.update_layout(barmode="group")
            fig_mkt.update_yaxes(title_text="USD ($ Millions)")
            st.plotly_chart(style_plotly(fig_mkt, 260), width="stretch")

            st.dataframe(
                mkt_df[
                    [
                        "Market",
                        "orders",
                        "net_sales",
                        "profit",
                        "margin_net_pct",
                        "late_delivery_rate_pct",
                        "performance_flag",
                    ]
                ].rename(
                    columns={
                        "orders": "Orders",
                        "net_sales": "Net Sales ($)",
                        "profit": "Profit ($)",
                        "margin_net_pct": "Margin (%)",
                        "late_delivery_rate_pct": "Late Delivery (%)",
                        "performance_flag": "Flag",
                    }
                ),
                width="stretch",
                hide_index=True,
                column_config={
                    "Net Sales ($)": st.column_config.NumberColumn(format="$%,.0f"),
                    "Profit ($)": st.column_config.NumberColumn(format="$%,.0f"),
                    "Margin (%)": st.column_config.NumberColumn(format="%.2f%%"),
                    "Late Delivery (%)": st.column_config.NumberColumn(format="%.1f%%"),
                },
            )

        with st.expander("Explore Shipping Mode, Payment Channel & Loss-Making Countries"):
            c_exp1, c_exp2 = st.columns(2)
            with c_exp1:
                st.markdown("**Shipping Mode Profitability & On-Time Risk**")
                st.dataframe(
                    overview["shipping_modes"][
                        ["Shipping Mode", "orders", "net_sales", "profit", "margin_net_pct", "late_delivery_rate_pct"]
                    ],
                    width="stretch",
                    hide_index=True,
                    column_config={
                        "net_sales": st.column_config.NumberColumn("Net Sales", format="$%,.0f"),
                        "profit": st.column_config.NumberColumn("Profit", format="$%,.0f"),
                        "margin_net_pct": st.column_config.NumberColumn("Margin %", format="%.2f%%"),
                        "late_delivery_rate_pct": st.column_config.NumberColumn("Late Risk %", format="%.1f%%"),
                    },
                )
            with c_exp2:
                st.markdown("**Loss-Making Countries (Net Profit < $0)**")
                loss_ctry = markets_bundle["loss_making_countries"]
                if loss_ctry.empty:
                    st.info("No loss-making countries in the current selection.")
                else:
                    st.dataframe(
                        loss_ctry[["Order Country", "Market", "orders", "net_sales", "profit", "margin_net_pct"]],
                        width="stretch",
                        hide_index=True,
                        column_config={
                            "net_sales": st.column_config.NumberColumn("Net Sales", format="$%,.0f"),
                            "profit": st.column_config.NumberColumn("Profit", format="$%,.2f"),
                            "margin_net_pct": st.column_config.NumberColumn("Margin %", format="%.2f%%"),
                        },
                    )

    # =======================================================================
    # TAB 2: Customer Value Dashboard
    # =======================================================================
    with tab2:
        cust_bundle = customer_contribution_analysis(fdf)
        tiers_df = cust_bundle["value_tiers"]
        segs_df = cust_bundle["segments"]

        st.markdown(
            f"""
            <div class="insight-box">
                <strong>Customer Value Diagnostics:</strong> Out of <b>{kpis['unique_customers']:,}</b> active customers,
                <b>{cust_bundle['loss_making_customer_count']:,}</b> accounts (<b>{cust_bundle['loss_making_customer_count'] / max(1, kpis['unique_customers']) * 100:.1f}%</b>)
                are net loss-making, destroying <b>${abs(cust_bundle['loss_making_customer_total_loss']):,.2f}</b> in cumulative profit.
            </div>
            """,
            unsafe_allow_html=True,
        )

        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Customer Value Tier Distribution")
            fig_tier_cust = make_subplots(specs=[[{"secondary_y": True}]])
            fig_tier_cust.add_trace(
                go.Bar(
                    x=tiers_df["value_tier"],
                    y=tiers_df["customers"],
                    name="Customer Count",
                    marker_color=PALETTE["navy"],
                ),
                secondary_y=False,
            )
            fig_tier_cust.add_trace(
                go.Bar(
                    x=tiers_df["value_tier"],
                    y=tiers_df["profit"] / 1000.0,
                    name="Total Profit ($K)",
                    marker_color=[PALETTE["emerald"], PALETTE["amber"], PALETTE["coral"]],
                ),
                secondary_y=True,
            )
            fig_tier_cust.update_yaxes(title_text="Customers", secondary_y=False)
            fig_tier_cust.update_yaxes(title_text="Total Profit ($K)", secondary_y=True)
            fig_tier_cust.update_layout(barmode="group")
            st.plotly_chart(style_plotly(fig_tier_cust, 380), width="stretch")

            st.dataframe(
                tiers_df[
                    [
                        "value_tier",
                        "customers",
                        "orders",
                        "net_sales",
                        "profit",
                        "avg_profit_per_customer",
                        "margin_net_pct",
                    ]
                ].rename(
                    columns={
                        "value_tier": "Value Tier",
                        "customers": "Customers",
                        "orders": "Orders",
                        "net_sales": "Net Sales ($)",
                        "profit": "Total Profit ($)",
                        "avg_profit_per_customer": "Avg Profit / Cust",
                        "margin_net_pct": "Margin (%)",
                    }
                ),
                width="stretch",
                hide_index=True,
                column_config={
                    "Net Sales ($)": st.column_config.NumberColumn(format="$%,.0f"),
                    "Total Profit ($)": st.column_config.NumberColumn(format="$%,.0f"),
                    "Avg Profit / Cust": st.column_config.NumberColumn(format="$%,.2f"),
                    "Margin (%)": st.column_config.NumberColumn(format="%.2f%%"),
                },
            )

        with c2:
            st.subheader("Segment Contribution (Consumer, Corporate, Home Office)")
            fig_seg = make_subplots(
                rows=1,
                cols=2,
                specs=[[{"type": "domain"}, {"type": "xy"}]],
                subplot_titles=("Share of Total Profit", "Net Sales & Margin by Segment"),
            )
            fig_seg.add_trace(
                go.Pie(
                    labels=segs_df["Customer Segment"],
                    values=segs_df["profit"].clip(lower=0),
                    hole=0.48,
                    marker_colors=[PALETTE["navy"], PALETTE["teal"], PALETTE["amber"]],
                ),
                row=1,
                col=1,
            )
            fig_seg.add_trace(
                go.Bar(
                    x=segs_df["Customer Segment"],
                    y=segs_df["net_sales"] / 1e6,
                    name="Net Sales ($M)",
                    marker_color=PALETTE["navy"],
                    text=segs_df["margin_net_pct"].map(lambda m: f"{m:.2f}% margin"),
                    textposition="outside",
                ),
                row=1,
                col=2,
            )
            fig_seg.update_yaxes(title_text="Net Sales ($M)", row=1, col=2)
            st.plotly_chart(style_plotly(fig_seg, 380), width="stretch")

            st.dataframe(
                segs_df[
                    [
                        "Customer Segment",
                        "unique_customers",
                        "orders",
                        "net_sales",
                        "profit",
                        "margin_net_pct",
                        "loss_rate_pct",
                    ]
                ].rename(
                    columns={
                        "unique_customers": "Customers",
                        "orders": "Orders",
                        "net_sales": "Net Sales ($)",
                        "profit": "Profit ($)",
                        "margin_net_pct": "Margin (%)",
                        "loss_rate_pct": "Loss Order Rate (%)",
                    }
                ),
                width="stretch",
                hide_index=True,
                column_config={
                    "Net Sales ($)": st.column_config.NumberColumn(format="$%,.0f"),
                    "Profit ($)": st.column_config.NumberColumn(format="$%,.0f"),
                    "Margin (%)": st.column_config.NumberColumn(format="%.2f%%"),
                    "Loss Order Rate (%)": st.column_config.NumberColumn(format="%.1f%%"),
                },
            )

        st.divider()
        t_col1, t_col2 = st.columns(2)
        with t_col1:
            st.subheader("Top 10 Most Profitable Customers")
            top10 = cust_bundle["top_10_customers"].copy()
            top10["label"] = top10["Customer Full Name"] + " (#" + top10["Customer Id"].astype(str) + ")"
            fig_top = px.bar(
                top10.sort_values("profit", ascending=True),
                x="profit",
                y="label",
                color="Customer Segment",
                orientation="h",
                hover_data={"net_sales": ":$,.2f", "orders": True, "margin_net_pct": ":.2f"},
                color_discrete_sequence=[PALETTE["emerald"], PALETTE["navy"], PALETTE["teal"]],
            )
            fig_top.update_xaxes(title_text="Total Profit ($)")
            fig_top.update_yaxes(title_text="")
            st.plotly_chart(style_plotly(fig_top, 370), width="stretch")

        with t_col2:
            st.subheader("Bottom 10 Customers (Highest Profit Loss)")
            bot10 = cust_bundle["bottom_10_customers"].copy()
            bot10["label"] = bot10["Customer Full Name"] + " (#" + bot10["Customer Id"].astype(str) + ")"
            fig_bot = px.bar(
                bot10.sort_values("profit", ascending=False),
                x="profit",
                y="label",
                color="Customer Segment",
                orientation="h",
                hover_data={"net_sales": ":$,.2f", "orders": True, "margin_net_pct": ":.2f"},
                color_discrete_sequence=[PALETTE["coral"], PALETTE["amber"], PALETTE["slate"]],
            )
            fig_bot.update_xaxes(title_text="Total Profit / Loss ($)")
            fig_bot.update_yaxes(title_text="")
            st.plotly_chart(style_plotly(fig_bot, 370), width="stretch")

    # =======================================================================
    # TAB 3: Product & Category Performance
    # =======================================================================
    with tab3:
        pc_bundle = product_category_analysis(fdf)
        cat_df = pc_bundle["categories"]
        prod_df = pc_bundle["products"]
        cat_mkt = pc_bundle["category_market"]

        n_loss_prod = len(pc_bundle["loss_making_products"])
        n_hr_lm_prod = len(pc_bundle["high_rev_low_margin_products"])
        st.markdown(
            f"""
            <div class="insight-box">
                <strong>Portfolio Diagnostics:</strong> Across <b>{len(cat_df)}</b> categories and <b>{len(prod_df)}</b> products,
                <b>{n_loss_prod}</b> products are net loss-making and <b>{n_hr_lm_prod}</b> products are flagged as
                <b>High-Revenue / Low-Margin</b> (high commercial volume dragging portfolio weighted margin).
            </div>
            """,
            unsafe_allow_html=True,
        )

        p1, p2 = st.columns([1.15, 1])
        with p1:
            st.subheader("Product Revenue vs. Profit Margin Matrix")
            fig_prod_scat = px.scatter(
                prod_df,
                x="net_sales",
                y="margin_net_pct",
                size="orders",
                color="performance_flag",
                color_discrete_map=FLAG_COLORS,
                hover_name="Product Name",
                hover_data={
                    "Category Name": True,
                    "net_sales": ":$,.0f",
                    "profit": ":$,.2f",
                    "margin_net_pct": ":.2f",
                    "loss_rate_pct": ":.1f",
                    "orders": ":,",
                },
                size_max=40,
            )
            fig_prod_scat.add_hline(
                y=kpis["profit_margin_net_pct"],
                line_dash="dash",
                line_color="#4A5568",
                annotation_text=f"Avg Margin: {kpis['profit_margin_net_pct']:.2f}%",
            )
            fig_prod_scat.add_hline(y=0, line_color=PALETTE["coral"], line_width=1.5)
            fig_prod_scat.update_xaxes(title_text="Net Sales ($)", type="log")
            fig_prod_scat.update_yaxes(title_text="Net Margin (%)", ticksuffix="%")
            st.plotly_chart(style_plotly(fig_prod_scat, 440), width="stretch")

        with p2:
            st.subheader("Top 12 & Bottom 8 Categories by Net Margin (%)")
            cat_sorted_m = cat_df.sort_values("margin_net_pct", ascending=True)
            cat_focus = pd.concat([cat_sorted_m.head(10), cat_sorted_m.tail(10)]).drop_duplicates("Category Name")
            fig_cat_bar = px.bar(
                cat_focus,
                x="margin_net_pct",
                y="Category Name",
                color="performance_flag",
                color_discrete_map=FLAG_COLORS,
                orientation="h",
                hover_data={"net_sales": ":$,.0f", "profit": ":$,.2f", "orders": ":,"},
            )
            fig_cat_bar.update_xaxes(title_text="Net Margin (%)", ticksuffix="%")
            fig_cat_bar.update_yaxes(title_text="")
            st.plotly_chart(style_plotly(fig_cat_bar, 440), width="stretch")

        st.subheader("Category × Market Profitability Heatmap (Net Margin %)")
        top_cats_heat = cat_df.head(20)["Category Name"].tolist()
        heat_src = cat_mkt[cat_mkt["Category Name"].isin(top_cats_heat)]
        if not heat_src.empty:
            pivot_margin = heat_src.pivot(
                index="Category Name", columns="Market", values="margin_net_pct"
            )
            fig_heat = px.imshow(
                pivot_margin,
                text_auto=".1f",
                aspect="auto",
                color_continuous_scale="RdYlGn",
                color_continuous_midpoint=kpis["profit_margin_net_pct"],
                labels=dict(color="Net Margin (%)"),
            )
            st.plotly_chart(style_plotly(fig_heat, 520), width="stretch")

        st.subheader("Flagged Products & Categories Watchlist")
        watch_prod = prod_df[
            prod_df["performance_flag"].isin(["Loss-Making", "High-Rev / Low-Margin", "Low-Margin Watch"])
        ].sort_values("margin_net_pct")
        st.dataframe(
            watch_prod[
                [
                    "Product Name",
                    "Category Name",
                    "orders",
                    "net_sales",
                    "profit",
                    "margin_net_pct",
                    "loss_rate_pct",
                    "performance_flag",
                ]
            ].rename(
                columns={
                    "orders": "Orders",
                    "net_sales": "Net Sales ($)",
                    "profit": "Profit ($)",
                    "margin_net_pct": "Margin (%)",
                    "loss_rate_pct": "Loss Order Rate (%)",
                    "performance_flag": "Flag",
                }
            ),
            width="stretch",
            hide_index=True,
            column_config={
                "Net Sales ($)": st.column_config.NumberColumn(format="$%,.0f"),
                "Profit ($)": st.column_config.NumberColumn(format="$%,.2f"),
                "Margin (%)": st.column_config.NumberColumn(format="%.2f%%"),
                "Loss Order Rate (%)": st.column_config.NumberColumn(format="%.1f%%"),
            },
        )

    # =======================================================================
    # TAB 4: Discount Impact Analyzer & What-If Simulator
    # =======================================================================
    with tab4:
        disc_bundle = discount_impact_diagnostics(fdf)
        curve_df = disc_bundle["rate_curve"]
        cohort_df = disc_bundle["cohort_comparison"]

        st.markdown(
            f"""
            <div class="insight-box">
                <strong>Discount Erosion Diagnostics:</strong> Zero-discount orders earn a
                <b>{disc_bundle['baseline_no_discount_margin_pct']:.2f}%</b> net margin, whereas discounted orders realize
                <b>{kpis['discounted_margin_pct']:.2f}%</b> net margin (<b>{kpis['discount_impact_ratio_pct']:.2f} pp</b> lower)
                and <b>{kpis['profit_margin_gross_pct']:.2f}%</b> effective gross margin across all volume.
                Sustained gross-margin erosion (&ge;250 bps loss) triggers at <b>{disc_bundle['erosion_threshold_rate_pct']:.0f}%</b> discount,
                with the steepest margin trough at <b>{disc_bundle['worst_margin_rate_pct']:.0f}%</b>
                (<b>{disc_bundle['worst_margin_net_pct']:.2f}%</b> net margin).
            </div>
            """,
            unsafe_allow_html=True,
        )

        d1, d2 = st.columns([1.4, 1])
        with d1:
            st.subheader("Discount Rate vs. Net Margin, Gross Margin & Loss-Order Rate")
            fig_curve = make_subplots(specs=[[{"secondary_y": True}]])
            fig_curve.add_trace(
                go.Scatter(
                    x=curve_df["discount_rate_pct"],
                    y=curve_df["margin_net_pct"],
                    name="Net Margin (%)",
                    mode="lines+markers",
                    line=dict(color=PALETTE["navy"], width=3),
                    marker=dict(size=7),
                ),
                secondary_y=False,
            )
            fig_curve.add_trace(
                go.Scatter(
                    x=curve_df["discount_rate_pct"],
                    y=curve_df["margin_gross_pct"],
                    name="Gross Margin (% of List)",
                    mode="lines+markers",
                    line=dict(color=PALETTE["emerald"], width=2.5, dash="dot"),
                    marker=dict(size=6),
                ),
                secondary_y=False,
            )
            fig_curve.add_trace(
                go.Bar(
                    x=curve_df["discount_rate_pct"],
                    y=curve_df["loss_rate_pct"],
                    name="Loss-Making Order Rate (%)",
                    marker_color=PALETTE["coral"],
                    opacity=0.35,
                ),
                secondary_y=True,
            )
            if disc_bundle["erosion_threshold_rate_pct"] > 0:
                fig_curve.add_vline(
                    x=disc_bundle["erosion_threshold_rate_pct"],
                    line_dash="dash",
                    line_color=PALETTE["amber"],
                    annotation_text=f"Erosion Threshold ({disc_bundle['erosion_threshold_rate_pct']:.0f}%)",
                )
            fig_curve.add_vline(
                x=disc_bundle["worst_margin_rate_pct"],
                line_dash="dot",
                line_color=PALETTE["coral"],
                annotation_text=f"Margin Trough ({disc_bundle['worst_margin_rate_pct']:.0f}%)",
                annotation_position="bottom right",
            )
            fig_curve.update_xaxes(title_text="Order Item Discount Rate (%)", ticksuffix="%")
            fig_curve.update_yaxes(title_text="Profit Margin (%)", ticksuffix="%", secondary_y=False)
            fig_curve.update_yaxes(title_text="Loss-Making Orders (%)", ticksuffix="%", secondary_y=True)
            st.plotly_chart(style_plotly(fig_curve, 430), width="stretch")

        with d2:
            st.subheader("With vs. Without Discount Cohort Comparison")
            fig_coh = go.Figure()
            fig_coh.add_trace(
                go.Bar(
                    x=cohort_df["cohort"],
                    y=cohort_df["margin_net_pct"],
                    name="Net Margin (%)",
                    marker_color=PALETTE["navy"],
                    text=cohort_df["margin_net_pct"].map(lambda v: f"{v:.2f}%"),
                    textposition="outside",
                )
            )
            fig_coh.add_trace(
                go.Bar(
                    x=cohort_df["cohort"],
                    y=cohort_df["margin_gross_pct"],
                    name="Gross Margin (%)",
                    marker_color=PALETTE["emerald"],
                    text=cohort_df["margin_gross_pct"].map(lambda v: f"{v:.2f}%"),
                    textposition="outside",
                )
            )
            fig_coh.update_layout(barmode="group")
            fig_coh.update_yaxes(title_text="Margin (%)", range=[0, max(16.0, float(cohort_df["margin_net_pct"].max()) + 3.0)])
            st.plotly_chart(style_plotly(fig_coh, 270), width="stretch")

            st.caption(
                f"Correlation Diagnostics — Pearson r (Discount vs. Order Profit Ratio): "
                f"`{disc_bundle['pearson_vs_profit_ratio']:.4f}` | "
                f"Spearman ρ: `{disc_bundle['spearman_vs_profit_ratio']:.4f}` | "
                f"Pearson r (Discount vs. Gross Margin %): `{disc_bundle['pearson_vs_gross_margin']:.4f}`"
            )

        # -------------------------------------------------------------------
        # Interactive What-If Discount Simulator
        # -------------------------------------------------------------------
        st.divider()
        st.subheader("Interactive What-If Discount Policy Simulator")
        st.caption(
            "Model projected revenue, discount savings, and bottom-line profit under revised discounting guardrails "
            "(holding implied unit product & fulfillment cost constant per order, with optional demand elasticity)."
        )

        sim_c1, sim_c2, sim_c3 = st.columns(3)
        with sim_c1:
            sim_mode_label = st.selectbox(
                "Simulation Policy Mode",
                options=[
                    "Cap Maximum Discount Rate",
                    "Apply Uniform Discount Rate",
                    "Shift Existing Rates (+/- pp)",
                ],
            )
        mode_map = {
            "Cap Maximum Discount Rate": "cap",
            "Apply Uniform Discount Rate": "uniform",
            "Shift Existing Rates (+/- pp)": "shift",
        }
        sim_mode = mode_map[sim_mode_label]

        with sim_c2:
            if sim_mode == "shift":
                sim_rate_pct = float(
                    st.slider(
                        "Discount Rate Shift (percentage points)",
                        min_value=-15,
                        max_value=15,
                        value=-5,
                        step=1,
                    )
                )
            else:
                sim_rate_pct = float(
                    st.slider(
                        "Target / Cap Discount Rate (%)",
                        min_value=0,
                        max_value=25,
                        value=12,
                        step=1,
                    )
                )

        with sim_c3:
            elasticity = float(
                st.slider(
                    "Volume Elasticity Sensitivity (0 = Pure Margin)",
                    min_value=0.0,
                    max_value=0.50,
                    value=0.10,
                    step=0.05,
                    help="0.10 means a 10 pp discount cut reduces unit demand by 1.0%.",
                )
            )

        sim = simulate_discount_scenario(
            fdf,
            mode=sim_mode,
            rate_pct=sim_rate_pct,
            demand_elasticity=elasticity,
        )

        s1, s2, s3, s4 = st.columns(4)
        s1.metric(
            "Projected Net Revenue",
            fmt_currency(sim["projected_net_sales"]),
            delta=fmt_currency(sim["projected_net_sales"] - sim["baseline_net_sales"]),
        )
        s2.metric(
            "Projected Total Profit",
            fmt_currency(sim["projected_profit"]),
            delta=fmt_currency(sim["profit_delta"]),
        )
        s3.metric(
            "Projected Net Margin",
            f"{sim['projected_margin_pct']:.2f}%",
            delta=f"{sim['margin_delta_bps']:+.1f} bps",
        )
        s4.metric(
            "Discount Spend Savings",
            fmt_currency(sim["discount_savings"]),
            delta=f"Projected Spend: {fmt_currency(sim['projected_discount'])}",
            delta_color="off",
        )

        sim_compare = pd.DataFrame(
            {
                "Metric": ["Net Sales ($)", "Discount Spend ($)", "Total Profit ($)"],
                "Baseline (Actual)": [
                    sim["baseline_net_sales"],
                    sim["baseline_discount"],
                    sim["baseline_profit"],
                ],
                "Simulated Policy": [
                    sim["projected_net_sales"],
                    sim["projected_discount"],
                    sim["projected_profit"],
                ],
            }
        )
        fig_sim = go.Figure()
        fig_sim.add_trace(
            go.Bar(
                x=sim_compare["Metric"],
                y=sim_compare["Baseline (Actual)"],
                name="Baseline (Actual)",
                marker_color=PALETTE["slate"],
            )
        )
        fig_sim.add_trace(
            go.Bar(
                x=sim_compare["Metric"],
                y=sim_compare["Simulated Policy"],
                name="Simulated Policy",
                marker_color=PALETTE["emerald"],
            )
        )
        fig_sim.update_layout(barmode="group")
        fig_sim.update_yaxes(title_text="USD ($)")
        st.plotly_chart(style_plotly(fig_sim, 330), width="stretch")


if __name__ == "__main__":
    main()

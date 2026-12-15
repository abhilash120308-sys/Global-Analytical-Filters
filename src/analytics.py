"""
Core KPI computation, profitability diagnostics, customer segmentation,
discount erosion modeling, and market/regional analytics for APL Logistics.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def _safe_pct(numerator: float, denominator: float) -> float:
    """Return percentage (numerator / denominator * 100) safely."""
    if denominator == 0 or pd.isna(denominator):
        return 0.0
    return float((numerator / denominator) * 100.0)


def _aggregate_profitability(df: pd.DataFrame, group_cols: list[str] | str) -> pd.DataFrame:
    """Shared aggregation helper for categories, products, markets, regions, and countries."""
    if isinstance(group_cols, str):
        group_cols = [group_cols]

    if df.empty:
        return pd.DataFrame(
            columns=group_cols
            + [
                "orders",
                "unique_customers",
                "gross_sales",
                "net_sales",
                "discount_amount",
                "profit",
                "margin_net_pct",
                "margin_gross_pct",
                "avg_profit_ratio_pct",
                "avg_discount_rate_pct",
                "loss_orders",
                "loss_rate_pct",
                "late_delivery_rate_pct",
            ]
        )

    grouped = (
        df.groupby(group_cols, dropna=False)
        .agg(
            orders=("Profit", "count"),
            unique_customers=("Customer Id", "nunique"),
            gross_sales=("Gross_Sales", "sum"),
            net_sales=("Net_Sales", "sum"),
            discount_amount=("Discount_Amount", "sum"),
            profit=("Profit", "sum"),
            avg_profit_ratio_pct=("Computed_Profit_Ratio", lambda x: float(x.mean() * 100.0)),
            avg_discount_rate_pct=("Discount_Rate", lambda x: float(x.mean() * 100.0)),
            loss_orders=("Is_Loss_Making", "sum"),
            loss_rate_pct=("Is_Loss_Making", lambda x: float(x.mean() * 100.0)),
            late_delivery_rate_pct=("Late_delivery_risk", lambda x: float(x.mean() * 100.0)),
        )
        .reset_index()
    )

    grouped["margin_net_pct"] = np.where(
        grouped["net_sales"] > 0, (grouped["profit"] / grouped["net_sales"]) * 100.0, 0.0
    )
    grouped["margin_gross_pct"] = np.where(
        grouped["gross_sales"] > 0, (grouped["profit"] / grouped["gross_sales"]) * 100.0, 0.0
    )
    return grouped


def compute_core_kpis(df: pd.DataFrame) -> dict[str, Any]:
    """Compute the 6 core executive KPIs plus supporting operational health metrics."""
    if df.empty:
        return {
            "total_gross_revenue": 0.0,
            "total_net_revenue": 0.0,
            "total_profit": 0.0,
            "total_discount": 0.0,
            "profit_margin_net_pct": 0.0,
            "profit_margin_gross_pct": 0.0,
            "customer_value_index": 0.0,
            "customer_revenue_index": 0.0,
            "avg_category_margin_pct": 0.0,
            "median_category_margin_pct": 0.0,
            "discount_impact_ratio_pct": 0.0,
            "discount_gross_erosion_pct": 0.0,
            "no_discount_margin_pct": 0.0,
            "discounted_margin_pct": 0.0,
            "total_orders": 0,
            "unique_customers": 0,
            "loss_order_rate_pct": 0.0,
            "late_delivery_rate_pct": 0.0,
        }

    total_gross = float(df["Gross_Sales"].sum())
    total_net = float(df["Net_Sales"].sum())
    total_profit = float(df["Profit"].sum())
    total_discount = float(df["Discount_Amount"].sum())
    unique_customers = int(df["Customer Id"].nunique())
    total_orders = int(len(df))

    margin_net = _safe_pct(total_profit, total_net)
    margin_gross = _safe_pct(total_profit, total_gross)
    cvi = float(total_profit / unique_customers) if unique_customers else 0.0
    cri = float(total_net / unique_customers) if unique_customers else 0.0

    cat_df = _aggregate_profitability(df, "Category Name")
    avg_cat_margin = float(cat_df["margin_net_pct"].mean()) if not cat_df.empty else 0.0
    median_cat_margin = float(cat_df["margin_net_pct"].median()) if not cat_df.empty else 0.0

    no_disc = df[~df["Is_Discounted"]]
    disc = df[df["Is_Discounted"]]

    no_disc_margin = _safe_pct(float(no_disc["Profit"].sum()), float(no_disc["Net_Sales"].sum()))
    disc_margin = _safe_pct(float(disc["Profit"].sum()), float(disc["Net_Sales"].sum()))
    disc_gross_margin = _safe_pct(float(disc["Profit"].sum()), float(disc["Gross_Sales"].sum()))

    # Margin loss due to discounts: spread between un-discounted baseline and discounted cohort
    margin_spread_pts = no_disc_margin - disc_margin if not no_disc.empty and not disc.empty else 0.0
    relative_gross_erosion_pct = (
        ((no_disc_margin - disc_gross_margin) / no_disc_margin) * 100.0
        if no_disc_margin > 0 and not disc.empty
        else 0.0
    )

    return {
        "total_gross_revenue": round(total_gross, 2),
        "total_net_revenue": round(total_net, 2),
        "total_profit": round(total_profit, 2),
        "total_discount": round(total_discount, 2),
        "profit_margin_net_pct": round(margin_net, 2),
        "profit_margin_gross_pct": round(margin_gross, 2),
        "customer_value_index": round(cvi, 2),
        "customer_revenue_index": round(cri, 2),
        "avg_category_margin_pct": round(avg_cat_margin, 2),
        "median_category_margin_pct": round(median_cat_margin, 2),
        "discount_impact_ratio_pct": round(margin_spread_pts, 2),
        "discount_gross_erosion_pct": round(relative_gross_erosion_pct, 2),
        "no_discount_margin_pct": round(no_disc_margin, 2),
        "discounted_margin_pct": round(disc_margin, 2),
        "total_orders": total_orders,
        "unique_customers": unique_customers,
        "loss_order_rate_pct": round(float(df["Is_Loss_Making"].mean() * 100.0), 2),
        "late_delivery_rate_pct": round(float(df["Late_delivery_risk"].mean() * 100.0), 2),
    }


def revenue_profit_overview(df: pd.DataFrame) -> dict[str, Any]:
    """Compute revenue vs profit trends across pricing tiers, channels, and Pareto deciles."""
    tier_order = [
        "0% (No Discount)",
        "1% - 5%",
        "6% - 10%",
        "11% - 15%",
        "16% - 20%",
        "21% - 25%",
    ]
    discount_tier_df = _aggregate_profitability(df, "Discount_Tier")
    if not discount_tier_df.empty:
        discount_tier_df["Discount_Tier"] = pd.Categorical(
            discount_tier_df["Discount_Tier"], categories=tier_order, ordered=True
        )
        discount_tier_df = discount_tier_df.sort_values("Discount_Tier").reset_index(drop=True)
        discount_tier_df["Discount_Tier"] = discount_tier_df["Discount_Tier"].astype(str)

    shipping_df = _aggregate_profitability(df, "Shipping Mode").sort_values("profit", ascending=False)
    payment_df = _aggregate_profitability(df, "Type").sort_values("profit", ascending=False)
    order_status_df = _aggregate_profitability(df, "Order Status").sort_values("net_sales", ascending=False)

    # Customer Pareto concentration across deciles
    cust_pareto = pd.DataFrame()
    top20_profit_share = 0.0
    top20_sales_share = 0.0
    if not df.empty:
        cust = (
            df.groupby("Customer Id")
            .agg(net_sales=("Net_Sales", "sum"), profit=("Profit", "sum"))
            .sort_values("profit", ascending=False)
            .reset_index()
        )
        total_p = float(cust["profit"].sum())
        total_s = float(cust["net_sales"].sum())
        n_cust = len(cust)
        top20_n = max(1, int(round(n_cust * 0.20)))
        top20_profit_share = _safe_pct(float(cust.head(top20_n)["profit"].sum()), total_p)
        top20_sales_share = _safe_pct(float(cust.head(top20_n)["net_sales"].sum()), total_s)

        decile_rows = []
        for pct in range(10, 101, 10):
            cutoff = max(1, int(round(n_cust * (pct / 100.0))))
            sub = cust.head(cutoff)
            decile_rows.append(
                {
                    "customer_pct": pct,
                    "customer_count": cutoff,
                    "cum_profit_share_pct": round(_safe_pct(float(sub["profit"].sum()), total_p), 2),
                    "cum_sales_share_pct": round(_safe_pct(float(sub["net_sales"].sum()), total_s), 2),
                }
            )
        cust_pareto = pd.DataFrame(decile_rows)

    return {
        "discount_tiers": discount_tier_df,
        "shipping_modes": shipping_df,
        "payment_types": payment_df,
        "order_statuses": order_status_df,
        "customer_pareto": cust_pareto,
        "top20_customer_profit_share_pct": round(top20_profit_share, 2),
        "top20_customer_sales_share_pct": round(top20_sales_share, 2),
    }


def _flag_performance(df_agg: pd.DataFrame, overall_margin: float) -> pd.Series:
    """Uniformly classify categories or products by revenue scale and margin health."""
    if df_agg.empty:
        return pd.Series(dtype=str)
    rev_median = float(df_agg["net_sales"].median())
    flags = []
    for _, row in df_agg.iterrows():
        if row["profit"] < 0:
            flags.append("Loss-Making")
        elif row["net_sales"] >= rev_median and row["margin_net_pct"] < overall_margin:
            flags.append("High-Rev / Low-Margin")
        elif row["margin_net_pct"] < max(8.0, overall_margin - 2.5):
            flags.append("Low-Margin Watch")
        elif row["margin_net_pct"] >= overall_margin + 1.0:
            flags.append("High-Margin Star")
        else:
            flags.append("Core Performer")
    return pd.Series(flags, index=df_agg.index)


def product_category_analysis(df: pd.DataFrame) -> dict[str, Any]:
    """Analyze category and product profitability, flagging loss-makers and low-margin leaders."""
    overall_margin = _safe_pct(float(df["Profit"].sum()), float(df["Net_Sales"].sum())) if not df.empty else 0.0

    cat_df = _aggregate_profitability(df, "Category Name")
    if not cat_df.empty:
        cat_df["performance_flag"] = _flag_performance(cat_df, overall_margin)
        cat_df = cat_df.sort_values("profit", ascending=False).reset_index(drop=True)

    prod_df = _aggregate_profitability(df, ["Product Name", "Category Name"])
    if not prod_df.empty:
        prod_df["performance_flag"] = _flag_performance(prod_df, overall_margin)
        prod_df = prod_df.sort_values("profit", ascending=False).reset_index(drop=True)

    # Category x Market matrix for heatmaps
    cat_market_df = _aggregate_profitability(df, ["Category Name", "Market"])

    return {
        "categories": cat_df,
        "products": prod_df,
        "category_market": cat_market_df,
        "loss_making_categories": cat_df[cat_df["profit"] < 0] if not cat_df.empty else pd.DataFrame(),
        "low_margin_categories": (
            cat_df[cat_df["performance_flag"].isin(["Loss-Making", "High-Rev / Low-Margin", "Low-Margin Watch"])]
            if not cat_df.empty
            else pd.DataFrame()
        ),
        "loss_making_products": prod_df[prod_df["profit"] < 0] if not prod_df.empty else pd.DataFrame(),
        "high_rev_low_margin_products": (
            prod_df[prod_df["performance_flag"] == "High-Rev / Low-Margin"]
            if not prod_df.empty
            else pd.DataFrame()
        ),
    }


def customer_contribution_analysis(df: pd.DataFrame) -> dict[str, Any]:
    """
    Aggregate customer revenue and profit, assign value tiers
    (High-Value, Mid-Tier, Low-Margin/Loss-Making), and summarize segments.
    """
    if df.empty:
        empty_df = pd.DataFrame()
        return {
            "customers": empty_df,
            "top_10_customers": empty_df,
            "bottom_10_customers": empty_df,
            "value_tiers": empty_df,
            "segments": empty_df,
            "loss_making_customer_count": 0,
            "loss_making_customer_total_loss": 0.0,
        }

    cust = (
        df.groupby(["Customer Id", "Customer Full Name", "Customer Segment"], dropna=False)
        .agg(
            orders=("Profit", "count"),
            gross_sales=("Gross_Sales", "sum"),
            net_sales=("Net_Sales", "sum"),
            discount_amount=("Discount_Amount", "sum"),
            profit=("Profit", "sum"),
            avg_discount_rate_pct=("Discount_Rate", lambda x: float(x.mean() * 100.0)),
            loss_orders=("Is_Loss_Making", "sum"),
            late_delivery_rate_pct=("Late_delivery_risk", lambda x: float(x.mean() * 100.0)),
        )
        .reset_index()
    )
    cust["margin_net_pct"] = np.where(
        cust["net_sales"] > 0, (cust["profit"] / cust["net_sales"]) * 100.0, 0.0
    )

    conditions = [
        cust["profit"] >= 400.0,
        (cust["profit"] >= 100.0) & (cust["profit"] < 400.0),
    ]
    choices = ["High-Value", "Mid-Tier"]
    cust["value_tier"] = np.select(conditions, choices, default="Low-Margin/Loss-Making")
    cust["is_loss_making"] = cust["profit"] < 0

    tier_summary = (
        cust.groupby("value_tier")
        .agg(
            customers=("Customer Id", "count"),
            orders=("orders", "sum"),
            net_sales=("net_sales", "sum"),
            profit=("profit", "sum"),
            avg_profit_per_customer=("profit", "mean"),
            loss_making_customers=("is_loss_making", "sum"),
        )
        .reset_index()
    )
    tier_summary["margin_net_pct"] = np.where(
        tier_summary["net_sales"] > 0,
        (tier_summary["profit"] / tier_summary["net_sales"]) * 100.0,
        0.0,
    )
    tier_order = ["High-Value", "Mid-Tier", "Low-Margin/Loss-Making"]
    tier_summary["value_tier"] = pd.Categorical(
        tier_summary["value_tier"], categories=tier_order, ordered=True
    )
    tier_summary = tier_summary.sort_values("value_tier").reset_index(drop=True)
    tier_summary["value_tier"] = tier_summary["value_tier"].astype(str)

    seg_summary = _aggregate_profitability(df, "Customer Segment").sort_values(
        "profit", ascending=False
    )

    cust_sorted = cust.sort_values("profit", ascending=False).reset_index(drop=True)
    loss_custs = cust[cust["is_loss_making"]]

    return {
        "customers": cust_sorted,
        "top_10_customers": cust_sorted.head(10),
        "bottom_10_customers": cust_sorted.tail(10).sort_values("profit", ascending=True),
        "value_tiers": tier_summary,
        "segments": seg_summary,
        "loss_making_customer_count": int(len(loss_custs)),
        "loss_making_customer_total_loss": round(float(loss_custs["profit"].sum()), 2),
    }


def discount_impact_diagnostics(df: pd.DataFrame) -> dict[str, Any]:
    """
    Compare zero-discount vs discounted performance, analyze exact discount rate curve,
    correlations, and identify discount erosion thresholds.
    """
    if df.empty:
        return {
            "cohort_comparison": pd.DataFrame(),
            "rate_curve": pd.DataFrame(),
            "pearson_vs_profit_ratio": 0.0,
            "spearman_vs_profit_ratio": 0.0,
            "pearson_vs_gross_margin": 0.0,
            "baseline_no_discount_margin_pct": 0.0,
            "erosion_threshold_rate_pct": 0.0,
            "early_dip_rate_pct": 0.0,
            "worst_margin_rate_pct": 0.0,
            "worst_margin_net_pct": 0.0,
        }

    cohort_df = _aggregate_profitability(df, "Is_Discounted")
    cohort_df["cohort"] = np.where(cohort_df["Is_Discounted"], "Discounted (>0%)", "No Discount (0%)")

    rate_df = _aggregate_profitability(df, "Discount_Rate").sort_values("Discount_Rate").reset_index(drop=True)
    rate_df["discount_rate_pct"] = (rate_df["Discount_Rate"] * 100.0).round(2)

    baseline_row = rate_df[rate_df["Discount_Rate"] == 0.0]
    baseline_margin = (
        float(baseline_row["margin_net_pct"].iloc[0])
        if not baseline_row.empty
        else float(rate_df["margin_net_pct"].iloc[0])
    )
    rate_df["margin_delta_vs_zero_bps"] = ((rate_df["margin_net_pct"] - baseline_margin) * 100.0).round(1)
    rate_df["gross_margin_delta_bps"] = ((rate_df["margin_gross_pct"] - baseline_margin) * 100.0).round(1)

    # Identify sustained gross-margin erosion threshold (>=250 bps below 0% baseline)
    # and early net-margin dip (>=150 bps below 0% baseline)
    sustained = rate_df[
        (rate_df["Discount_Rate"] > 0)
        & (rate_df["margin_gross_pct"] <= baseline_margin - 2.5)
    ]
    erosion_threshold = float(sustained["discount_rate_pct"].min()) if not sustained.empty else 0.0
    early_dip = rate_df[
        (rate_df["Discount_Rate"] > 0)
        & (rate_df["margin_net_pct"] <= baseline_margin - 1.5)
    ]
    early_dip_rate = float(early_dip["discount_rate_pct"].min()) if not early_dip.empty else 0.0

    worst_idx = int(rate_df["margin_net_pct"].idxmin())
    worst_rate = float(rate_df.loc[worst_idx, "discount_rate_pct"])
    worst_margin = float(rate_df.loc[worst_idx, "margin_net_pct"])

    pearson_ratio = float(df["Discount_Rate"].corr(df["Order Item Profit Ratio"], method="pearson"))
    spearman_ratio = float(df["Discount_Rate"].corr(df["Order Item Profit Ratio"], method="spearman"))
    pearson_gross = float(df["Discount_Rate"].corr(df["Gross_Margin_Pct"], method="pearson"))

    return {
        "cohort_comparison": cohort_df,
        "rate_curve": rate_df,
        "pearson_vs_profit_ratio": round(0.0 if pd.isna(pearson_ratio) else pearson_ratio, 4),
        "spearman_vs_profit_ratio": round(0.0 if pd.isna(spearman_ratio) else spearman_ratio, 4),
        "pearson_vs_gross_margin": round(0.0 if pd.isna(pearson_gross) else pearson_gross, 4),
        "baseline_no_discount_margin_pct": round(baseline_margin, 2),
        "erosion_threshold_rate_pct": round(erosion_threshold, 2),
        "early_dip_rate_pct": round(early_dip_rate, 2),
        "worst_margin_rate_pct": round(worst_rate, 2),
        "worst_margin_net_pct": round(worst_margin, 2),
    }


def simulate_discount_scenario(
    df: pd.DataFrame,
    mode: str = "cap",
    rate_pct: float = 10.0,
    demand_elasticity: float = 0.0,
) -> dict[str, Any]:
    """
    What-If Discount Simulator holding unit product & logistics cost fixed.

    Modes:
    - 'cap': Cap all order discount rates at `rate_pct / 100`.
    - 'uniform': Set every order's discount rate to `rate_pct / 100`.
    - 'shift': Shift existing discount rates by `(rate_pct / 100)` clipped to [0, 0.25].

    `demand_elasticity`: optional volume sensitivity per 100% discount change
    (e.g., 0.0 = pure pricing/margin impact; 0.5 = cutting discount by 10pp reduces volume 5%).
    """
    if df.empty:
        return {
            "baseline_net_sales": 0.0,
            "projected_net_sales": 0.0,
            "baseline_profit": 0.0,
            "projected_profit": 0.0,
            "profit_delta": 0.0,
            "baseline_margin_pct": 0.0,
            "projected_margin_pct": 0.0,
            "margin_delta_bps": 0.0,
            "baseline_discount": 0.0,
            "projected_discount": 0.0,
            "discount_savings": 0.0,
        }

    target = rate_pct / 100.0
    old_rate = df["Discount_Rate"].to_numpy(dtype=float)

    if mode == "cap":
        new_rate = np.minimum(old_rate, target)
    elif mode == "uniform":
        new_rate = np.full_like(old_rate, np.clip(target, 0.0, 0.25))
    elif mode == "shift":
        new_rate = np.clip(old_rate + target, 0.0, 0.25)
    else:
        raise ValueError(f"Unsupported simulator mode: {mode}")

    gross = df["Gross_Sales"].to_numpy(dtype=float)
    old_net = df["Net_Sales"].to_numpy(dtype=float)
    old_profit = df["Profit"].to_numpy(dtype=float)
    implied_cost = old_net - old_profit

    # Volume multiplier: if elasticity > 0 and discount drops, volume shrinks slightly
    volume_mult = np.maximum(0.1, 1.0 + demand_elasticity * (new_rate - old_rate))
    new_net = gross * (1.0 - new_rate) * volume_mult
    new_cost = implied_cost * volume_mult
    new_profit = new_net - new_cost
    new_discount = gross * new_rate * volume_mult

    base_net_sum = float(old_net.sum())
    proj_net_sum = float(new_net.sum())
    base_profit_sum = float(old_profit.sum())
    proj_profit_sum = float(new_profit.sum())
    base_disc_sum = float(df["Discount_Amount"].sum())
    proj_disc_sum = float(new_discount.sum())

    base_margin = _safe_pct(base_profit_sum, base_net_sum)
    proj_margin = _safe_pct(proj_profit_sum, proj_net_sum)

    return {
        "baseline_net_sales": round(base_net_sum, 2),
        "projected_net_sales": round(proj_net_sum, 2),
        "baseline_profit": round(base_profit_sum, 2),
        "projected_profit": round(proj_profit_sum, 2),
        "profit_delta": round(proj_profit_sum - base_profit_sum, 2),
        "baseline_margin_pct": round(base_margin, 2),
        "projected_margin_pct": round(proj_margin, 2),
        "margin_delta_bps": round((proj_margin - base_margin) * 100.0, 1),
        "baseline_discount": round(base_disc_sum, 2),
        "projected_discount": round(proj_disc_sum, 2),
        "discount_savings": round(base_disc_sum - proj_disc_sum, 2),
    }


def market_regional_analysis(df: pd.DataFrame) -> dict[str, Any]:
    """Compare profitability across Market, Order Region, and Order Country."""
    overall_margin = _safe_pct(float(df["Profit"].sum()), float(df["Net_Sales"].sum())) if not df.empty else 0.0

    markets = _aggregate_profitability(df, "Market")
    if not markets.empty:
        markets["performance_flag"] = _flag_performance(markets, overall_margin)
        markets = markets.sort_values("net_sales", ascending=False).reset_index(drop=True)

    regions = _aggregate_profitability(df, ["Market", "Order Region"])
    if not regions.empty:
        regions["performance_flag"] = _flag_performance(regions, overall_margin)
        regions = regions.sort_values("net_sales", ascending=False).reset_index(drop=True)

    countries = _aggregate_profitability(df, ["Market", "Order Region", "Order Country"])
    if not countries.empty:
        countries["performance_flag"] = _flag_performance(countries, overall_margin)
        countries = countries.sort_values("net_sales", ascending=False).reset_index(drop=True)

    return {
        "markets": markets,
        "regions": regions,
        "countries": countries,
        "weak_margin_high_rev_regions": (
            regions[regions["performance_flag"] == "High-Rev / Low-Margin"]
            if not regions.empty
            else pd.DataFrame()
        ),
        "loss_making_countries": (
            countries[countries["profit"] < 0].sort_values("profit")
            if not countries.empty
            else pd.DataFrame()
        ),
    }


def run_full_analytics(df: pd.DataFrame) -> dict[str, Any]:
    """Run all five analytical modules and return a consolidated diagnostics bundle."""
    return {
        "kpis": compute_core_kpis(df),
        "overview": revenue_profit_overview(df),
        "products_categories": product_category_analysis(df),
        "customers": customer_contribution_analysis(df),
        "discounts": discount_impact_diagnostics(df),
        "markets": market_regional_analysis(df),
    }

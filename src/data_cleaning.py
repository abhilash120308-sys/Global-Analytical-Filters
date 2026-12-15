"""
Data validation, cleaning, financial reconciliation, and feature engineering
for the APL Logistics / KWE Group Supply Chain Analytics pipeline.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_ROOT_CSV = PROJECT_ROOT / "APL_Logistics.csv"
RAW_DATA_CSV = DATA_DIR / "raw_apl_logistics.csv"
CLEANED_DATA_CSV = DATA_DIR / "cleaned_apl_logistics.csv"
CLEANING_AUDIT_JSON = DATA_DIR / "cleaning_audit.json"

NUMERIC_CURRENCY_COLS = [
    "Benefit per order",
    "Sales per customer",
    "Order Item Discount",
    "Order Item Product Price",
    "Order Item Total",
    "Order Profit Per Order",
    "Product Price",
    "Sales",
]

NUMERIC_RATIO_COLS = [
    "Order Item Discount Rate",
    "Order Item Profit Ratio",
]

NUMERIC_INT_COLS = [
    "Days for shipping (real)",
    "Days for shipment (scheduled)",
    "Late_delivery_risk",
    "Category Id",
    "Customer Id",
    "Department Id",
    "Order Customer Id",
    "Order Item Quantity",
]

STRING_COLS = [
    "Type",
    "Delivery Status",
    "Category Name",
    "Customer City",
    "Customer Country",
    "Customer Fname",
    "Customer Lname",
    "Customer Segment",
    "Customer State",
    "Customer Street",
    "Department Name",
    "Market",
    "Order City",
    "Order Country",
    "Order Region",
    "Order State",
    "Order Status",
    "Product Name",
    "Shipping Mode",
]


def ensure_data_directory(source_path: Path | None = None) -> Path:
    """Ensure `data/` exists and contains a raw copy of APL_Logistics.csv."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    candidate = source_path or (RAW_ROOT_CSV if RAW_ROOT_CSV.exists() else RAW_DATA_CSV)
    if not candidate.exists():
        raise FileNotFoundError(
            f"Raw dataset not found at {RAW_ROOT_CSV} or {RAW_DATA_CSV}."
        )
    if candidate.resolve() != RAW_DATA_CSV.resolve() and not RAW_DATA_CSV.exists():
        shutil.copy2(candidate, RAW_DATA_CSV)
    return candidate


def load_raw_dataset(filepath: Path | None = None) -> tuple[pd.DataFrame, str]:
    """Load raw CSV with automatic encoding detection."""
    target = ensure_data_directory(filepath)
    last_error: Exception | None = None
    for enc in ("utf-8", "latin1", "cp1252"):
        try:
            df = pd.read_csv(target, encoding=enc, low_memory=False)
            return df, enc
        except UnicodeDecodeError as exc:
            last_error = exc
    raise UnicodeDecodeError(
        "utf-8", b"", 0, 1, f"Unable to decode {target}: {last_error}"
    )


def _normalize_whitespace(series: pd.Series) -> pd.Series:
    """Collapse repeated internal spaces and strip outer whitespace for non-null strings."""
    return series.map(lambda v: " ".join(str(v).split()) if pd.notna(v) else v)


def _assign_discount_tier(rate: pd.Series) -> pd.Series:
    """Bucket Order Item Discount Rate into interpretable pricing tiers."""
    bins = [-0.001, 0.0, 0.05, 0.10, 0.15, 0.20, 1.0]
    labels = [
        "0% (No Discount)",
        "1% - 5%",
        "6% - 10%",
        "11% - 15%",
        "16% - 20%",
        "21% - 25%",
    ]
    return pd.cut(rate, bins=bins, labels=labels).astype(str)


def clean_and_engineer(
    df_raw: pd.DataFrame, encoding_used: str = "latin1"
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """
    Validate financial integrity, handle nulls/duplicates/zero-values,
    normalize currency & text fields, and engineer analytics features.
    """
    df = df_raw.copy()
    audit: dict[str, Any] = {
        "encoding_detected": encoding_used,
        "raw_rows": int(len(df)),
        "raw_columns": int(df.shape[1]),
        "nulls_before": {
            col: int(cnt) for col, cnt in df.isna().sum().items() if cnt > 0
        },
    }

    # 1. Deduplication check
    exact_dups = int(df.duplicated().sum())
    if exact_dups > 0:
        df = df.drop_duplicates().reset_index(drop=True)
    audit["exact_duplicates_removed"] = exact_dups

    # 2. String normalization
    whitespace_fixes = 0
    for col in STRING_COLS:
        if col in df.columns:
            before = df[col].copy()
            df[col] = _normalize_whitespace(df[col])
            changed = int(((before.fillna("") != df[col].fillna(""))).sum())
            whitespace_fixes += changed
    audit["string_whitespace_normalizations"] = whitespace_fixes

    # 3. Missing value handling
    df["Customer Lname"] = df["Customer Lname"].fillna("").astype(str).str.strip()
    df["Customer Fname"] = df["Customer Fname"].fillna("").astype(str).str.strip()
    df["Customer Full Name"] = (
        (df["Customer Fname"] + " " + df["Customer Lname"])
        .str.strip()
        .replace("", "Unknown Customer")
    )

    df["Customer Zipcode"] = df["Customer Zipcode"].map(
        lambda z: str(int(round(float(z)))).zfill(5) if pd.notna(z) else "UNKNOWN"
    )

    # 4. Coerce and normalize currency / numeric fields
    for col in NUMERIC_CURRENCY_COLS:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").round(2)

    for col in NUMERIC_RATIO_COLS:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").round(4)

    for col in NUMERIC_INT_COLS:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype("int64")

    # Drop any corrupted rows missing core sales or profit after coercion
    invalid_core = int(
        df[["Sales", "Order Item Total", "Order Profit Per Order"]].isna().any(axis=1).sum()
    )
    if invalid_core > 0:
        df = df.dropna(subset=["Sales", "Order Item Total", "Order Profit Per Order"]).reset_index(drop=True)
    audit["invalid_numeric_rows_dropped"] = invalid_core

    # Drop non-positive sales rows if any exist (recorded in audit)
    non_positive_sales = int(((df["Sales"] <= 0) | (df["Order Item Total"] <= 0)).sum())
    if non_positive_sales > 0:
        df = df[(df["Sales"] > 0) & (df["Order Item Total"] > 0)].reset_index(drop=True)
    audit["non_positive_sales_rows_removed"] = non_positive_sales

    # 5. Financial identity reconciliation & audit checks
    benefit_diff = float((df["Benefit per order"] - df["Order Profit Per Order"]).abs().max())
    total_diff = float((df["Order Item Total"] - df["Sales per customer"]).abs().max())
    price_diff = float((df["Product Price"] - df["Order Item Product Price"]).abs().max())
    cust_id_diff = int((df["Customer Id"] - df["Order Customer Id"]).abs().max())

    calc_sales = (df["Order Item Product Price"] * df["Order Item Quantity"]).round(2)
    sales_formula_diff = float((df["Sales"] - calc_sales).abs().max())
    net_formula_diff = float(
        (df["Order Item Total"] - (df["Sales"] - df["Order Item Discount"])).abs().max()
    )

    # Recompute exact profit margin % to avoid 2-decimal rounding distortion in raw ratio
    df["Gross_Sales"] = df["Sales"]
    df["Net_Sales"] = df["Order Item Total"]
    df["Discount_Amount"] = df["Order Item Discount"]
    df["Discount_Rate"] = df["Order Item Discount Rate"]
    df["Profit"] = df["Order Profit Per Order"]

    df["Profit_Margin_Pct"] = np.where(
        df["Net_Sales"] > 0, (df["Profit"] / df["Net_Sales"]) * 100.0, 0.0
    ).round(4)
    df["Gross_Margin_Pct"] = np.where(
        df["Gross_Sales"] > 0, (df["Profit"] / df["Gross_Sales"]) * 100.0, 0.0
    ).round(4)
    df["Computed_Profit_Ratio"] = np.where(
        df["Net_Sales"] > 0, df["Profit"] / df["Net_Sales"], 0.0
    ).round(4)

    df["Is_Discounted"] = df["Discount_Rate"] > 0
    df["Is_Loss_Making"] = df["Profit"] < 0
    df["Is_Zero_Profit"] = df["Profit"] == 0
    df["Is_Canceled_Or_Fraud"] = df["Order Status"].isin(["CANCELED", "SUSPECTED_FRAUD"])
    df["Discount_Tier"] = _assign_discount_tier(df["Discount_Rate"])
    df["Shipping_Delay_Days"] = (
        df["Days for shipping (real)"] - df["Days for shipment (scheduled)"]
    )

    # Record audit diagnostics
    audit["financial_reconciliation"] = {
        "max_abs_diff_benefit_vs_order_profit": round(benefit_diff, 6),
        "max_abs_diff_order_total_vs_sales_per_customer": round(total_diff, 6),
        "max_abs_diff_product_price": round(price_diff, 6),
        "max_abs_diff_customer_id": cust_id_diff,
        "max_abs_diff_sales_vs_price_x_qty": round(sales_formula_diff, 6),
        "max_abs_diff_net_vs_gross_minus_discount": round(net_formula_diff, 6),
    }
    audit["record_flags"] = {
        "cleaned_rows": int(len(df)),
        "cleaned_columns": int(df.shape[1]),
        "zero_discount_orders": int((~df["Is_Discounted"]).sum()),
        "discounted_orders": int(df["Is_Discounted"].sum()),
        "loss_making_orders": int(df["Is_Loss_Making"].sum()),
        "zero_profit_orders": int(df["Is_Zero_Profit"].sum()),
        "canceled_or_fraud_orders": int(df["Is_Canceled_Or_Fraud"].sum()),
        "late_delivery_orders": int((df["Late_delivery_risk"] == 1).sum()),
    }
    audit["nulls_after"] = {
        col: int(cnt) for col, cnt in df.isna().sum().items() if cnt > 0
    }
    audit["currency_totals_usd"] = {
        "gross_sales": round(float(df["Gross_Sales"].sum()), 2),
        "net_sales": round(float(df["Net_Sales"].sum()), 2),
        "total_discount": round(float(df["Discount_Amount"].sum()), 2),
        "total_profit": round(float(df["Profit"].sum()), 2),
    }

    return df, audit


def run_cleaning_pipeline(
    source_path: Path | None = None,
    save_outputs: bool = True,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Execute end-to-end loading, validation, cleaning, and artifact persistence."""
    df_raw, encoding_used = load_raw_dataset(source_path)
    df_clean, audit = clean_and_engineer(df_raw, encoding_used=encoding_used)

    if save_outputs:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        df_clean.to_csv(CLEANED_DATA_CSV, index=False, encoding="utf-8")
        with open(CLEANING_AUDIT_JSON, "w", encoding="utf-8") as fh:
            json.dump(audit, fh, indent=2)

    return df_clean, audit


def load_cleaned_dataset() -> pd.DataFrame:
    """Load the cleaned dataset if already generated; otherwise run the pipeline."""
    if CLEANED_DATA_CSV.exists():
        df = pd.read_csv(
            CLEANED_DATA_CSV,
            encoding="utf-8",
            dtype={"Customer Zipcode": str},
            low_memory=False,
        )
        df["Customer Lname"] = df["Customer Lname"].fillna("")
        return df
    df_clean, _ = run_cleaning_pipeline(save_outputs=True)
    return df_clean


if __name__ == "__main__":
    cleaned_df, audit_report = run_cleaning_pipeline(save_outputs=True)
    print("Cleaning pipeline complete.")
    print(json.dumps(audit_report, indent=2))

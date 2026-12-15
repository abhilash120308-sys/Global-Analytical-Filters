# Supply Chain Customer, Product & Profitability Analytics (APL Logistics / KWE Group)

Production-ready data validation, commercial profitability diagnostics, and interactive **Streamlit + Plotly** executive dashboard analyzing **180,519 supply chain orders** across **20,652 customers**, **50 categories**, **118 products**, and **164 countries**.

---

## Project Architecture

```text
.
├── APL_Logistics.csv                 # Source dataset (180,519 rows x 40 columns)
├── data/
│   ├── raw_apl_logistics.csv         # Managed raw snapshot
│   ├── cleaned_apl_logistics.csv     # Validated & feature-engineered dataset (55 columns)
│   └── cleaning_audit.json           # Financial reconciliation & quality audit report
├── src/
│   ├── __init__.py
│   ├── data_cleaning.py              # Encoding detection, reconciliation, normalization & features
│   └── analytics.py                  # Core KPIs, Pareto, product/customer/market diagnostics & simulator
├── app.py                            # Interactive 4-tab Streamlit + Plotly executive dashboard
├── reports/
│   ├── research_paper.md             # Full empirical findings, methodology & recommendations
│   └── executive_summary.md          # Leadership & stakeholder executive brief
├── requirements.txt
└── README.md
```

---

## Quickstart

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run Data Cleaning & Financial Validation Pipeline
```bash
python src/data_cleaning.py
```
This validates accounting identities (`Sales == Price * Quantity`, `Order Item Total == Sales - Discount`, `Benefit per order == Order Profit Per Order`), normalizes whitespace and missing fields, engineers margin/discount/delay features, and writes `data/cleaned_apl_logistics.csv` and `data/cleaning_audit.json`.

### 3. Launch the Interactive Streamlit Dashboard
```bash
streamlit run app.py
```

---

## Dashboard Capabilities (`app.py`)

- **Sidebar Global Filters:** `Customer Segment`, `Market`, `Order Region`, `Category Name`, `Product Name`, `Order Item Discount Rate (%)` range slider, and `Exclude Canceled & Suspected Fraud Orders` toggle.
- **6 Top-Line KPI Cards:** Net & Gross Revenue, Total Profit, Net & Gross Profit Margin (%), Customer Value Index, Average Category Margin, and Discount Impact Ratio.
- **4 Analytical Tabs:**
  1. **Revenue & Profit Overview:** Margin trends across discount tiers, customer Pareto concentration curve, regional profit vs. net sales scatter, market summary, and shipping/country drill-downs.
  2. **Customer Value Dashboard:** Value tier distribution (`High-Value`, `Mid-Tier`, `Low-Margin/Loss-Making`), segment contribution (`Consumer`, `Corporate`, `Home Office`), and Top 10 / Bottom 10 profit customers.
  3. **Product & Category Performance:** Product revenue-vs-margin matrix, category margin rankings, Category × Market profitability heatmap, and flagged loss-making / high-rev-low-margin watchlists.
  4. **Discount Impact Analyzer:** 0%–25% discount erosion curve (highlighting the 12% threshold and 20% trough), with-vs-without discount comparison, correlation diagnostics, and an interactive **What-If Discount Policy Simulator** with demand elasticity sensitivity.

---

## Key Verified Insights

- **Net Revenue / Profit:** **\$33.05M** net sales (**\$36.78M** gross), **\$3.97M** profit (**12.00%** net margin, **10.78%** gross margin).
- **Profit Concentration:** Top **20%** of customers drive **79.17%** of profit; **4,069 loss-making customers** destroy **\$1.08M**.
- **Discount Erosion:** Zero-discount orders earn **13.09%** margin vs. **11.93%** discounted net margin (**10.84%** trough at **20%** discount). Capping discounts at **12%** projects **+\$765K–\$808K** profit recovery.
- **Regional & Operational Risk:** **Pacific Asia** (`11.54%`) and **Germany** (`10.46%`) trail margin benchmarks; **54.83%** of orders face late-delivery risk (**95.32%** in `First Class`).

# PLP Data Analysis Assignment 3: Duka Sales and Agent Cleanup

## Repository name
`plp-da-a3-duka-sales-and-agent-cleanup`

## Project overview
This project analyses Duka Electronics sales and cleans a mobile-money agent transaction dataset. It demonstrates exploratory data analysis, feature engineering, grouped summaries, Excel formulas, data-quality auditing, reusable pandas cleaning functions and validation.

## Repository structure
```text
plp-da-a3-duka-sales-and-agent-cleanup/
├── README.md
├── generate_data.py
├── requirements.txt
├── duka_sales_exploration.ipynb
├── cleaning_pipeline.py
├── agent_cleanup.ipynb
├── excel/
│   └── duka_branch_summary.xlsx
└── outputs/
    ├── premium_online_coast_capital.csv
    └── agent_transactions_clean.csv
```

The raw generated CSV files (`duka_sales.csv`, `agents.csv`, and `agent_transactions.csv`) are intentionally not included in the repository. Generate them locally using `generate_data.py`.

## Setup
Use Python 3.10 or later.

```bash
python -m venv .venv
```

Activate the environment:

Windows PowerShell:
```powershell
.venv\Scripts\Activate.ps1
```

macOS/Linux:
```bash
source .venv/bin/activate
```

Install dependencies and generate the source data:
```bash
pip install -r requirements.txt
python generate_data.py
```

## Run the notebooks
Start Jupyter:
```bash
jupyter notebook
```

Run these notebooks from top to bottom:
1. `duka_sales_exploration.ipynb`
2. `agent_cleanup.ipynb`

The notebooks save their requested output CSV files under `outputs/`. The sales notebook documents the inspection, creates analysis columns, calculates KPIs, filters Premium Online orders from Nairobi and Mombasa, and checks the Excel workbook totals. The agent notebook creates an audit table, imports and calls `clean_agent_data()`, validates the cleaned result, creates county and weekly summaries, and includes a Data Quality Report.

## Excel workbook
`excel/duka_branch_summary.xlsx` contains:
- `SalesData`: generated orders and revenue.
- `RegionLookup`: branch-to-region lookup table.
- `Branch Summary`: `SUMIFS`, `COUNTIF`, `RANK.EQ`, and `XLOOKUP` formulas.
- `Pivot Summary`: branch-by-channel revenue cross-tab generated from the source data.

Open the workbook in a recent version of Microsoft Excel to calculate the formulas. The `Pivot Summary` sheet is a pivot-style summary table; to create a native Excel PivotTable, select the `SalesData` range, choose **Insert → PivotTable**, place `branch` in Rows, `channel` in Columns, and `revenue` in Values (Sum).

## Cleaning decisions
- Duplicate `txn_id`: keep the first occurrence.
- `txn_type`: standardise to `Deposit` or `Withdrawal`.
- `amount`: convert to numeric; flag missing/invalid source values and impute with the transaction-type median (global median fallback).
- IQR outliers: flag and retain for investigation rather than automatically deleting potentially legitimate transactions.
- Unknown agent IDs: retain transactions, mark `unknown_agent`, and use `Unknown` for county.

## Important submission checks
- Confirm the GitHub repository is **public** and named exactly `plp-da-a3-duka-sales-and-agent-cleanup`.
- Keep all required files at the exact paths shown above.
- Do not commit the three raw generated CSV files.
- Restart the notebook kernel and run each notebook from the first cell to the last cell before submitting, so outputs are visible.

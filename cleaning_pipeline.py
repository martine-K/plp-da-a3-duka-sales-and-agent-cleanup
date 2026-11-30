"""Reusable cleaning pipeline for the Duka agent transaction dataset."""

from __future__ import annotations

import numpy as np
import pandas as pd


def _parse_dates(series: pd.Series) -> pd.Series:
    """Parse ISO dates and slash-separated dates without losing valid rows."""
    try:
        return pd.to_datetime(series, format="mixed", errors="coerce")
    except (TypeError, ValueError):
        # Compatibility fallback for older pandas versions.
        return pd.to_datetime(series, errors="coerce")


def clean_agent_data(txns: pd.DataFrame, agents: pd.DataFrame):
    """
    Clean transactions and attach agent county information.

    Returns
    -------
    clean_df : pandas.DataFrame
        One row per transaction ID, with standardised types, parsed dates,
        amount-quality flags, outlier flags and agent details.
    cleaning_log : list[dict]
        A record of the main cleaning actions and affected row counts.

    Decisions
    ---------
    - Duplicate txn_id values: keep the first occurrence.
    - txn_type: standardise case/whitespace to Deposit or Withdrawal.
    - amount: convert to numeric; missing or invalid values are flagged and
      imputed using the median for that transaction type (global median as
      fallback). Imputed values are clearly flagged.
    - Outliers: use the IQR rule on observed valid amounts. Flag, do not delete.
    - Unknown agents: retain the transaction and label county as Unknown.
    """
    required_txn = {"txn_id", "agent_id", "txn_type", "amount", "txn_date"}
    required_agent = {"agent_id", "county"}
    missing_txn = required_txn - set(txns.columns)
    missing_agent = required_agent - set(agents.columns)
    if missing_txn:
        raise ValueError(f"Transactions missing columns: {sorted(missing_txn)}")
    if missing_agent:
        raise ValueError(f"Agents missing columns: {sorted(missing_agent)}")

    clean = txns.copy()
    log = []

    before = len(clean)
    clean = clean.drop_duplicates(subset="txn_id", keep="first").copy()
    removed = before - len(clean)
    log.append({
        "step": "Remove duplicate transaction IDs",
        "affected_rows": removed,
        "details": "Kept the first row for each txn_id."
    })

    # Standardise transaction types.
    original_type = clean["txn_type"].copy()
    normalised = original_type.astype("string").str.strip().str.lower()
    type_map = {"deposit": "Deposit", "withdrawal": "Withdrawal"}
    clean["txn_type"] = normalised.map(type_map)
    invalid_type = int(clean["txn_type"].isna().sum())
    log.append({
        "step": "Standardise txn_type",
        "affected_rows": int((original_type.astype("string") != clean["txn_type"].astype("string")).sum()),
        "details": f"Mapped values to Deposit/Withdrawal; {invalid_type} unrecognised values remain missing."
    })

    # Parse amount and preserve a flag for all missing/invalid source values.
    source_amount = clean["amount"].copy()
    numeric_amount = pd.to_numeric(source_amount, errors="coerce")
    clean["amount_imputed"] = numeric_amount.isna()
    invalid_amount_count = int(clean["amount_imputed"].sum())

    # IQR limits use valid, observed amounts before imputation.
    observed = numeric_amount.dropna()
    if len(observed):
        q1 = observed.quantile(0.25)
        q3 = observed.quantile(0.75)
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        clean["is_outlier"] = numeric_amount.notna() & (
            (numeric_amount < lower) | (numeric_amount > upper)
        )
    else:
        lower, upper = np.nan, np.nan
        clean["is_outlier"] = False

    clean["amount"] = numeric_amount
    global_median = numeric_amount.median()
    for txn_type in ("Deposit", "Withdrawal"):
        mask = clean["amount"].isna() & clean["txn_type"].eq(txn_type)
        type_median = clean.loc[clean["txn_type"].eq(txn_type), "amount"].median()
        fill_value = type_median if pd.notna(type_median) else global_median
        if pd.notna(fill_value):
            clean.loc[mask, "amount"] = fill_value

    log.append({
        "step": "Convert and impute amount",
        "affected_rows": invalid_amount_count,
        "details": "Coerced non-numeric values to missing, flagged them in amount_imputed, then used transaction-type median (global median fallback)."
    })
    log.append({
        "step": "Flag IQR outliers",
        "affected_rows": int(clean["is_outlier"].sum()),
        "details": f"Observed-value IQR limits: {lower:.2f} to {upper:.2f}. Outliers are retained for review, not deleted."
    })

    # Parse mixed date formats.
    original_dates = clean["txn_date"].copy()
    clean["txn_date"] = _parse_dates(clean["txn_date"])
    invalid_dates = int(clean["txn_date"].isna().sum())
    changed_dates = int((original_dates.astype("string") != clean["txn_date"].dt.strftime("%Y-%m-%d").astype("string")).sum())
    log.append({
        "step": "Parse txn_date",
        "affected_rows": changed_dates,
        "details": f"Converted dates to pandas datetime; {invalid_dates} values could not be parsed."
    })

    # Many-to-one left join; keep transactions even if an agent is unknown.
    agent_lookup = agents[["agent_id", "county"]].drop_duplicates("agent_id")
    clean = clean.merge(
        agent_lookup,
        on="agent_id",
        how="left",
        validate="many_to_one",
        indicator="_agent_merge"
    )
    clean["unknown_agent"] = clean["_agent_merge"].eq("left_only")
    unknown_count = int(clean["unknown_agent"].sum())
    clean["county"] = clean["county"].fillna("Unknown")
    clean = clean.drop(columns="_agent_merge")

    log.append({
        "step": "Match transactions to agent register",
        "affected_rows": unknown_count,
        "details": "Left join preserved unmatched transactions; unknown agents are labelled county='Unknown'."
    })

    clean = clean.sort_values(["txn_date", "txn_id"], na_position="last").reset_index(drop=True)
    return clean, log

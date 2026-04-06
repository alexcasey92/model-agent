"""
cube_ingest.py — Phase 0.5 Cube Intake & Data Quality Assessment
==================================================================
Implements Step 0 (Schema Discovery) and Step 1 (Data Quality Assessment)
from the Phase 0.5 Cube Analysis Agent Instructions.

This tool profiles a customer-level data cube, classifies columns into
analytical categories, detects the cube grain (logo×month, wide-format,
transaction-level, snapshot), runs data quality checks, and produces a
structured JSON report that governs all downstream analysis steps.

Usage:
    python cube_ingest.py <cube_file> [--schema <schema.json>] [--output-dir DIR]

The tool accepts CSV, TSV, gzipped CSV (.csv.gz), Excel (.xlsx, .xls), and Parquet files.

Output:
    - cube_profile.json — Full schema classification, grain detection, data
      quality assessment, and acceptance gate status
    - schema.json — Column classification dict for downstream tools

Dependencies:
    - pandas >= 1.5.0
    - numpy >= 1.20.0
    - openpyxl >= 3.1.0 (for Excel input)

Optional:
    - pyarrow (for Parquet input)
"""

import argparse
import gzip
import hashlib
import json
import os
import sys
import warnings
from collections import OrderedDict
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore", category=pd.errors.DtypeWarning)


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

ANALYTICAL_CATEGORIES = [
    "identifier", "temporal", "segment", "balance", "revenue",
    "cost", "profit", "activity", "status", "normalized",
]

# Keyword heuristics for auto-classification
CLASSIFICATION_HINTS = {
    "identifier": [
        "logo", "customer", "account", "client", "user", "merchant",
        "company", "org", "tenant", "subscriber", "_id", "id_",
        "loan", "seller", "buyer", "borrower", "advertiser",
    ],
    "temporal": [
        "month", "date", "period", "time", "year", "quarter",
        "activation", "cohort", "created", "signup", "start",
        "mob", "months_on_book", "vintage",
    ],
    "segment": [
        "segment", "category", "tier", "plan", "icp", "vertical",
        "industry", "geo", "region", "channel", "source", "type",
        "classification", "group", "bucket", "size",
    ],
    "balance": [
        "balance", "aum", "deposit", "treasury", "checking",
        "savings", "outstanding", "principal",
    ],
    "revenue": [
        "revenue", "income", "mrr", "arr", "subscription", "usage_rev",
        "interchange", "fee", "spread", "yield", "net_rev",
    ],
    "cost": [
        "cost", "cogs", "expense", "processing", "interest_expense",
        "servicing", "support_cost",
    ],
    "profit": [
        "profit", "gp", "gross_profit", "contribution", "margin",
        "ebitda",
    ],
    "activity": [
        "spend", "transaction", "volume", "tpv", "gmv", "api_call",
        "session", "login", "usage", "active_day", "action",
    ],
    "status": [
        "active", "status", "flag", "is_", "has_", "churn",
        "paying", "trial", "cancelled", "suspended",
    ],
    "normalized": [
        "normalized", "adjusted", "annualized", "rate_adjusted",
    ],
}


# ---------------------------------------------------------------------------
# File loading
# ---------------------------------------------------------------------------

def load_cube(filepath: str, sheet: str = None) -> pd.DataFrame:
    """Load a cube file into a DataFrame. Supports CSV, TSV, gzip CSV, Excel, Parquet."""
    path = Path(filepath)

    if not path.exists():
        raise FileNotFoundError(f"Cube file not found: {filepath}")

    suffix = path.suffix.lower()
    suffixes = [s.lower() for s in path.suffixes]

    if ".csv" in suffixes and ".gz" in suffixes:
        return pd.read_csv(filepath, compression="gzip", low_memory=False)
    elif suffix == ".csv":
        return pd.read_csv(filepath, low_memory=False)
    elif suffix == ".tsv":
        return pd.read_csv(filepath, sep="\t", low_memory=False)
    elif suffix == ".xlsx":
        import openpyxl as _openpyxl
        wb = _openpyxl.load_workbook(filepath, read_only=True, data_only=True)
        sheet_names = wb.sheetnames
        wb.close()
        if len(sheet_names) > 1 and sheet is None:
            warnings.warn(
                f"Workbook has {len(sheet_names)} sheets: {sheet_names}. "
                f"Loading first sheet ('{sheet_names[0]}'). "
                f"Use --sheet to specify a different sheet.",
                UserWarning,
                stacklevel=2,
            )
        return pd.read_excel(filepath, engine="openpyxl", sheet_name=sheet or 0)
    elif suffix == ".xls":
        import xlrd as _xlrd
        wb = _xlrd.open_workbook(filepath)
        sheet_names = wb.sheet_names()
        if len(sheet_names) > 1 and sheet is None:
            warnings.warn(
                f"Workbook has {len(sheet_names)} sheets: {sheet_names}. "
                f"Loading first sheet ('{sheet_names[0]}'). "
                f"Use --sheet to specify a different sheet.",
                UserWarning,
                stacklevel=2,
            )
        return pd.read_excel(filepath, engine="xlrd", sheet_name=sheet or 0)
    elif suffix == ".parquet":
        return pd.read_parquet(filepath)
    else:
        # Try CSV as fallback
        try:
            return pd.read_csv(filepath, low_memory=False)
        except Exception:
            raise ValueError(f"Unsupported file format: {suffix}. "
                             f"Supported: .csv, .csv.gz, .xlsx, .xls, .parquet, .tsv")


def file_sha256(filepath: str) -> str:
    """Compute SHA-256 hash of a file for provenance tracking."""
    h = hashlib.sha256()
    opener = gzip.open if filepath.endswith(".gz") else open
    with opener(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------------------
# Step 0: Schema Discovery
# ---------------------------------------------------------------------------

def profile_columns(df: pd.DataFrame) -> list:
    """Profile every column: dtype, unique count, null rate, samples."""
    profiles = []
    for col in df.columns:
        n_unique = int(df[col].nunique())
        n_null = int(df[col].isna().sum())
        pct_null = round(n_null / len(df) * 100, 2) if len(df) > 0 else 0.0
        samples = df[col].dropna().head(3).tolist()
        # Convert numpy types to native Python for JSON serialization
        samples = [_to_native(s) for s in samples]

        profiles.append({
            "column": col,
            "dtype": str(df[col].dtype),
            "n_unique": n_unique,
            "n_null": n_null,
            "pct_null": pct_null,
            "samples": samples,
        })
    return profiles


def _to_native(val):
    """Convert numpy/pandas types to native Python for JSON serialization."""
    if isinstance(val, (np.integer,)):
        return int(val)
    if isinstance(val, (np.floating,)):
        return float(val)
    if isinstance(val, (np.bool_,)):
        return bool(val)
    if isinstance(val, pd.Timestamp):
        return str(val)
    return val


def infer_column_role(df: pd.DataFrame, col: str) -> dict:
    """
    First-principles column analysis based on data characteristics, not name.
    Returns a role inference with confidence and reasoning.
    """
    series = df[col]
    dtype = str(series.dtype)
    n_unique = int(series.nunique())
    n_rows = len(df)
    pct_null = round(series.isna().sum() / n_rows * 100, 2) if n_rows > 0 else 0
    cardinality_ratio = n_unique / n_rows if n_rows > 0 else 0

    inference = {
        "dtype": dtype,
        "n_unique": n_unique,
        "cardinality_ratio": round(cardinality_ratio, 4),
        "suggested_category": None,
        "confidence": "low",
        "reasoning": "",
    }

    # High-cardinality unique → likely identifier
    # Float columns with high cardinality are metrics, not IDs. Datetime is temporal.
    # Int columns with high cardinality could be IDs (loan_id = 12345).
    is_float = pd.api.types.is_float_dtype(series)
    is_datetime = pd.api.types.is_datetime64_any_dtype(series)
    if cardinality_ratio > 0.5 and n_unique > 100 and not is_float and not is_datetime:
        inference["suggested_category"] = "identifier"
        inference["confidence"] = "medium"
        inference["reasoning"] = (
            f"High cardinality ({n_unique:,} unique / {n_rows:,} rows = "
            f"{cardinality_ratio:.1%}) suggests a per-entity key."
        )
        return inference

    # Panel-data identifier: moderate cardinality where each value repeats
    # (e.g., 350 customers × 12 months = 4,200 rows, cardinality ~8%)
    if (0.01 < cardinality_ratio <= 0.5
            and n_unique >= 20
            and not is_float
            and not is_datetime):
        value_counts = series.value_counts()
        median_repeats = float(value_counts.median())
        if median_repeats >= 3:
            inference["suggested_category"] = "identifier"
            inference["confidence"] = "medium"
            inference["reasoning"] = (
                f"Panel-data pattern: {n_unique:,} unique values, each appearing "
                f"~{median_repeats:.0f} times. Likely entity ID in longitudinal data."
            )
            return inference

    # Datetime dtype → temporal
    if pd.api.types.is_datetime64_any_dtype(series):
        inference["suggested_category"] = "temporal"
        inference["confidence"] = "high"
        inference["reasoning"] = "Native datetime dtype."
        return inference

    # Date-parseable strings → temporal
    if not pd.api.types.is_numeric_dtype(series) and n_unique <= max(n_rows * 0.2, 50):
        sample = series.dropna().head(20)
        if len(sample) > 0:
            try:
                parsed = pd.to_datetime(sample, errors="coerce")
                if parsed.notna().sum() > len(sample) * 0.8:
                    inference["suggested_category"] = "temporal"
                    inference["confidence"] = "medium"
                    inference["reasoning"] = (
                        f"Values parse as dates ({parsed.notna().sum()}/{len(sample)} samples)."
                    )
                    return inference
            except Exception:
                pass

    # Boolean / binary → status
    if n_unique <= 2 and pct_null < 5:
        inference["suggested_category"] = "status"
        inference["confidence"] = "medium"
        vals = set(series.dropna().unique())
        inference["reasoning"] = f"Binary column ({vals})."
        return inference

    # Low-cardinality categorical → segment candidate
    if not pd.api.types.is_numeric_dtype(series) and 2 < n_unique <= 50:
        inference["suggested_category"] = "segment"
        inference["confidence"] = "medium"
        inference["reasoning"] = (
            f"Low-cardinality categorical ({n_unique} unique values) — likely a segment."
        )
        return inference

    # Numeric with many unique values → metric (revenue, balance, activity, cost, or profit)
    if dtype in ("float64", "int64", "float32", "int32") and n_unique > 20:
        non_null = series.dropna()
        if len(non_null) > 0:
            has_negatives = bool((non_null < 0).any())
            pct_zero = float((non_null == 0).sum() / len(non_null))

            if has_negatives:
                inference["suggested_category"] = "profit"
                inference["confidence"] = "low"
                inference["reasoning"] = (
                    "Numeric with negative values — could be profit, cost, or net metric."
                )
            elif pct_zero > 0.3:
                inference["suggested_category"] = "activity"
                inference["confidence"] = "low"
                inference["reasoning"] = (
                    f"Numeric with {pct_zero:.0%} zeros — sparse metric, "
                    f"possibly activity or balance."
                )
            else:
                inference["suggested_category"] = "revenue"
                inference["confidence"] = "low"
                inference["reasoning"] = (
                    "Non-negative numeric with continuous distribution — "
                    "could be revenue, balance, or activity. Needs name or context."
                )
        return inference

    # Low-cardinality int → could be segment or status
    if dtype in ("int64", "int32") and n_unique <= 20:
        inference["suggested_category"] = "segment"
        inference["confidence"] = "low"
        inference["reasoning"] = (
            f"Low-cardinality integer ({n_unique} values) — could be tier, flag, or code."
        )
        return inference

    inference["reasoning"] = "No strong signal from data characteristics alone."
    return inference


def classify_columns(
    df: pd.DataFrame,
    schema_override: dict = None,
) -> dict:
    """
    Classify every column into an analytical category.

    Two-pass approach:
    1. First-principles: profile each column's data characteristics
       (dtype, cardinality, value distribution) to infer its likely role.
    2. Keyword match: use column name heuristics to refine or override
       the data-driven inference.

    The final classification is stored in the schema dict. A separate
    'classification_detail' dict captures both signals so the Corp Dev
    Manager (or downstream agent) can review where keyword and data
    signals disagree.

    If schema_override is provided, those assignments take precedence.
    """
    schema = {cat: [] for cat in ANALYTICAL_CATEGORIES}
    schema["unclassified"] = []

    classification_detail = {}

    # Apply overrides first
    classified_cols = set()
    if schema_override:
        for cat, cols in schema_override.items():
            if cat in schema:
                for c in cols:
                    if c in df.columns:
                        schema[cat].append(c)
                        classified_cols.add(c)
                        classification_detail[c] = {
                            "final_category": cat,
                            "method": "override",
                            "confidence": "high",
                        }

    # Classify remaining columns
    for col in df.columns:
        if col in classified_cols:
            continue

        # Pass 1: first-principles data inference
        fp_inference = infer_column_role(df, col)

        # Pass 2: keyword match
        col_lower = col.lower().replace(" ", "_")
        keyword_match = None

        # Exact matches first (prevents "id" matching "period", "grid", etc.)
        EXACT_MATCHES = {
            "identifier": {"id", "uid", "key", "pk"},
        }
        for cat, exact_kws in EXACT_MATCHES.items():
            if col_lower in exact_kws:
                keyword_match = cat
                break

        # Substring matches
        if keyword_match is None:
            for cat, keywords in CLASSIFICATION_HINTS.items():
                for kw in keywords:
                    if kw in col_lower:
                        keyword_match = cat
                        break
                if keyword_match:
                    break

        # Resolve: keyword match wins when available (names are usually
        # more informative than data patterns for distinguishing revenue
        # vs. balance vs. activity). Data inference is the fallback and
        # also serves as a sanity check.
        detail = {
            "data_inference": fp_inference["suggested_category"],
            "data_confidence": fp_inference["confidence"],
            "data_reasoning": fp_inference["reasoning"],
            "keyword_match": keyword_match,
        }

        if keyword_match:
            final_cat = keyword_match
            detail["method"] = "keyword"
            detail["confidence"] = "high"

            # Sanity check: keyword classification can be clearly wrong when
            # column name partially matches a keyword in the wrong category.
            # e.g., "loan_type" matches "loan" → identifier, but it's a segment.
            data_cat = fp_inference["suggested_category"]
            data_conf = fp_inference["confidence"]

            # Protected identifier patterns: these column names are
            # unambiguously entity keys even at low cardinality.
            # The demotion heuristic is designed for ambiguous partial
            # matches (e.g., "loan_type" matching "loan"), not for
            # names that end in "_id" or match canonical identifier forms.
            PROTECTED_ID_EXACT = {
                "customer_id", "account_id", "logo_id", "user_id",
                "client_id", "merchant_id", "company_id", "org_id",
                "tenant_id", "subscriber_id", "entity_id", "seller_id",
                "buyer_id", "borrower_id", "advertiser_id", "loan_id",
            }
            is_protected = (
                col_lower in PROTECTED_ID_EXACT
                or col_lower.endswith("_id")
                or col_lower.startswith("id_")
            )

            override_data = False
            if (keyword_match == "identifier"
                    and data_cat == "segment"
                    and data_conf in ("medium", "high")
                    and fp_inference.get("n_unique", 0) <= 50
                    and not is_protected):
                # Keyword says identifier but only a few unique values
                # AND the name is ambiguous (not a canonical ID pattern)
                # → demote to segment
                override_data = True
            elif (keyword_match == "identifier"
                    and data_cat == "status"
                    and data_conf in ("medium", "high")):
                # Keyword says identifier but column is binary → clearly status
                override_data = True

            if override_data:
                final_cat = data_cat
                detail["method"] = "data_override"
                detail["confidence"] = data_conf
                detail["override_reason"] = (
                    f"Keyword matched '{keyword_match}' but data pattern "
                    f"({fp_inference['reasoning']}) is incompatible. "
                    f"Using data inference: '{data_cat}'."
                )
            elif is_protected and data_cat == "segment" and fp_inference.get("n_unique", 0) <= 50:
                detail["disagreement"] = (
                    f"Keyword says '{keyword_match}' and column name is a protected "
                    f"identifier pattern, but data has only {fp_inference['n_unique']} "
                    f"unique values. Keeping as identifier — verify this is an entity key, "
                    f"not a categorical label."
                )
            elif (data_cat
                    and data_cat != keyword_match
                    and data_conf in ("medium", "high")):
                # Flag disagreement but keyword still wins
                detail["disagreement"] = (
                    f"Keyword says '{keyword_match}' but data pattern suggests "
                    f"'{data_cat}' "
                    f"({fp_inference['reasoning']}). Review recommended."
                )
        elif fp_inference["suggested_category"] and fp_inference["confidence"] in ("medium", "high"):
            final_cat = fp_inference["suggested_category"]
            detail["method"] = "data_inference"
            detail["confidence"] = fp_inference["confidence"]
        else:
            final_cat = "unclassified"
            detail["method"] = "unresolved"
            detail["confidence"] = "low"
            if fp_inference["suggested_category"]:
                detail["suggestion"] = (
                    f"Data pattern weakly suggests '{fp_inference['suggested_category']}': "
                    f"{fp_inference['reasoning']}"
                )

        detail["final_category"] = final_cat
        classification_detail[col] = detail
        schema[final_cat].append(col)

    # Store detail alongside schema for downstream review
    schema["_classification_detail"] = classification_detail

    return schema


def detect_grain(df: pd.DataFrame, schema: dict) -> dict:
    """
    Detect what each row represents and return a grain string.

    Supported grain taxonomy:
      "long_format_monthly" — one row per customer per observation month (supported end-to-end)
      "wide_format"         — pivoted periods as columns (detected, not transformed)
      "contract_level"      — contract start/end dates, no period column (detected, not supported)
      "unknown"             — doesn't match any pattern

    Returns dict for backward compat: {"grain": str, "id_column": ..., "time_column": ..., "detail": str}
    """
    id_cols = schema.get("identifier", [])
    time_cols = schema.get("temporal", [])
    id_col = id_cols[0] if id_cols else None
    time_col = time_cols[0] if time_cols else None

    result = {
        "grain": "unknown",
        "id_column": id_col,
        "time_column": time_col,
        "detail": "",
    }

    if not id_col:
        result["grain"] = "unknown"
        result["detail"] = "No customer identifier column found — cannot determine grain."
        return result

    # Check for contract-level columns
    # - contract_id present: always contract_level (contract IDs don't appear in panel data)
    # - start_date + end_date with no separate panel period column: contract_level
    col_names_lower = {c.lower() for c in df.columns}
    has_contract_id = any(kw in col_names_lower for kw in ("contract_id",))
    has_boundary_cols = (
        any(kw in col_names_lower for kw in ("start_date", "contract_start"))
        and any(kw in col_names_lower for kw in ("end_date", "contract_end", "expiry"))
    )
    # time_col may be set to start_date/end_date itself; only treat as non-contract if there's
    # a separate period/month column that is not a boundary column
    boundary_col_names_lower = {"start_date", "contract_start", "end_date", "contract_end", "expiry"}
    time_col_is_only_boundary = time_col and time_col.lower() in boundary_col_names_lower
    has_separate_period_col = time_col and not time_col_is_only_boundary
    if has_contract_id or (has_boundary_cols and not has_separate_period_col):
        result["grain"] = "contract_level"
        result["detail"] = (
            "Contract-level cube detected (contract_id/start_date/end_date present, "
            "no period column). Supported end-to-end: long_format_monthly only."
        )
        return result

    if time_col:
        rows_per_id = df.groupby(id_col)[time_col].nunique()
        median_periods = float(rows_per_id.median())

        if median_periods > 1:
            # Check if it looks like transaction-level (very high rows per ID)
            mean_periods = float(rows_per_id.mean())
            max_periods = int(rows_per_id.max())

            if mean_periods > 100:
                result["grain"] = "unknown"
                result["detail"] = (f"High density: {mean_periods:.0f} rows/logo avg, "
                                    f"{max_periods} max. Likely transaction-level — "
                                    "needs aggregation to logo × month.")
            else:
                result["grain"] = "long_format_monthly"
                result["detail"] = (f"Panel data: {median_periods:.0f} months/logo median, "
                                    f"{int(rows_per_id.max())} max. "
                                    f"{int(df[id_col].nunique()):,} unique logos.")
        else:
            result["grain"] = "unknown"
            result["detail"] = f"One row per logo with period column — snapshot-like. {int(df[id_col].nunique()):,} unique logos."
    else:
        # No temporal column — check for wide format or contract level
        date_like_cols = [c for c in df.columns if _looks_like_date_column(c)]
        numeric_cols = df.select_dtypes(include="number").columns

        if len(date_like_cols) > 6:
            result["grain"] = "wide_format"
            result["detail"] = (f"{len(date_like_cols)} date-like columns detected. "
                                f"Likely customer × month wide panel. "
                                "Detection only — melt to long_format_monthly to analyze.")
        elif len(numeric_cols) > 12 and df[id_col].nunique() == len(df):
            result["grain"] = "wide_format"
            result["detail"] = (f"{len(numeric_cols)} numeric columns, 1 row per logo. "
                                f"Likely wide-format panel. "
                                "Detection only — melt to long_format_monthly to analyze.")
        else:
            result["grain"] = "unknown"
            result["detail"] = f"No temporal dimension detected. {int(df[id_col].nunique()):,} unique logos."

    return result


def _looks_like_date_column(col_name: str) -> bool:
    """Heuristic: does the column name look like a date or contain a date-like suffix?
    Matches pure date columns (e.g., '2024-01') and prefixed variants (e.g., 'rev_2024_01')."""
    import re
    col = str(col_name).strip()
    patterns = [
        r"^\d{4}[-/]\d{1,2}$",              # 2024-01, 2024/1
        r"^\d{4}[-/]\d{1,2}[-/]\d{1,2}$",  # 2024-01-01
        r"^[A-Za-z]{3}[-\s]\d{2,4}$",       # Jan-24, Jan 2024
        r"^\d{1,2}[-/]\d{4}$",              # 01/2024
        r".+\d{4}[-/_]\d{1,2}$",            # rev_2024_01, mrr_2024-01
    ]
    return any(re.match(p, col) for p in patterns)


def coerce_types(df: pd.DataFrame, schema: dict) -> dict:
    """
    Force correct types on classified columns.
    Returns a coercion report: {column: {original_dtype, coerced_nulls}}.
    """
    report = {}

    # Numeric columns
    numeric_cats = ["balance", "revenue", "cost", "profit", "activity", "normalized"]
    for cat in numeric_cats:
        for col in schema.get(cat, []):
            if col not in df.columns:
                continue
            if df[col].dtype == "object":
                original_non_null = int(df[col].notna().sum())
                df[col] = pd.to_numeric(df[col], errors="coerce")
                coerced_nulls = original_non_null - int(df[col].notna().sum())
                if coerced_nulls > 0:
                    report[col] = {
                        "original_dtype": "object",
                        "coerced_nulls": coerced_nulls,
                        "action": "pd.to_numeric(errors='coerce')",
                    }

    # Date columns
    for col in schema.get("temporal", []):
        if col not in df.columns:
            continue
        if df[col].dtype == "object":
            original_non_null = int(df[col].notna().sum())
            df[col] = pd.to_datetime(df[col], errors="coerce")
            coerced_nulls = original_non_null - int(df[col].notna().sum())
            if coerced_nulls > 0:
                report[col] = {
                    "original_dtype": "object",
                    "coerced_nulls": coerced_nulls,
                    "action": "pd.to_datetime(errors='coerce')",
                }

    # Status/boolean columns
    for col in schema.get("status", []):
        if col not in df.columns:
            continue
        if df[col].dtype == "object":
            truthy = {"true", "yes", "y", "1", "active", "t"}
            df[col] = df[col].astype(str).str.strip().str.lower().isin(truthy)
            report[col] = {
                "original_dtype": "object",
                "coerced_nulls": 0,
                "action": "boolean coercion (truthy set)",
            }

    return report


# ---------------------------------------------------------------------------
# Step 1: Data Quality Assessment
# ---------------------------------------------------------------------------

def clean_rows(df: pd.DataFrame, schema: dict) -> dict:
    """Remove placeholder/test rows and handle duplicates."""
    id_col = schema["identifier"][0] if schema["identifier"] else None
    time_cols = schema.get("temporal", [])
    time_col = time_cols[0] if time_cols else None
    report = {"original_rows": len(df)}

    if id_col:
        # Remove placeholders
        placeholder_mask = df[id_col].isin([0, "0", "00:00:00", "test", "TEST", "", np.nan])
        if id_col in df.columns and df[id_col].dtype == "object":
            placeholder_mask = placeholder_mask | df[id_col].str.strip().eq("")
        n_placeholder = int(placeholder_mask.sum())
        if n_placeholder > 0:
            df.drop(df[placeholder_mask].index, inplace=True)
        report["placeholders_removed"] = n_placeholder

        # Duplicate detection
        if time_col and time_col in df.columns:
            dupes = df.duplicated(subset=[id_col, time_col], keep=False)
            n_dupes = int(dupes.sum())
            pct_dupes = round(n_dupes / len(df) * 100, 2) if len(df) > 0 else 0
            report["duplicate_rows"] = n_dupes
            report["duplicate_pct"] = pct_dupes
            report["duplicate_severity"] = "CRITICAL" if pct_dupes > 1.0 else "ok"

            if n_dupes > 0 and pct_dupes <= 1.0:
                df.drop_duplicates(subset=[id_col, time_col], keep="last", inplace=True)
                report["duplicate_action"] = "deduplicated (keep last)"
            elif n_dupes > 0:
                report["duplicate_action"] = "flagged for Corp Dev Manager (>1%)"
        else:
            report["duplicate_rows"] = 0
    else:
        report["placeholders_removed"] = 0
        report["duplicate_rows"] = 0

    report["cleaned_rows"] = len(df)
    return report


def assess_missing_values(df: pd.DataFrame) -> list:
    """Compute per-column null rates with severity flags."""
    results = []
    for col in df.columns:
        n_null = int(df[col].isna().sum())
        pct_null = round(n_null / len(df) * 100, 2) if len(df) > 0 else 0

        if pct_null > 5:
            severity = "CRITICAL"
        elif pct_null > 1:
            severity = "moderate"
        elif pct_null > 0:
            severity = "minor"
        else:
            severity = "clean"

        if pct_null > 0:
            results.append({
                "column": col,
                "n_null": n_null,
                "pct_null": pct_null,
                "severity": severity,
            })

    return results


def assess_segments(df: pd.DataFrame, schema: dict, min_population: int = 200) -> dict:
    """Tabulate segment distribution and flag thin segments."""
    seg_cols = schema.get("segment", [])
    if not seg_cols:
        return {"status": "no_segment_column", "distributions": {}}

    id_col = schema["identifier"][0] if schema["identifier"] else None
    results = {"distributions": {}}

    for seg_col in seg_cols[:3]:  # Cap at 3 segment columns
        if seg_col not in df.columns:
            continue

        n_null = int(df[seg_col].isna().sum())
        if n_null > 0:
            df[seg_col] = df[seg_col].fillna("Unknown")

        if id_col:
            seg_dist = df.groupby(seg_col)[id_col].nunique().sort_values(ascending=False)
        else:
            seg_dist = df[seg_col].value_counts()

        segments = []
        for seg_name, count in seg_dist.items():
            count_int = int(count)
            segments.append({
                "segment": str(seg_name),
                "count": count_int,
                "thin": count_int < min_population,
            })

        results["distributions"][seg_col] = {
            "n_segments": len(segments),
            "null_filled": n_null,
            "segments": segments,
            "thin_segments": [s["segment"] for s in segments if s["thin"]],
        }

    return results


def assess_temporal_coverage(df: pd.DataFrame, schema: dict) -> dict:
    """Document temporal coverage: date range, month count, cohort depth."""
    time_cols = schema.get("temporal", [])
    id_col = schema["identifier"][0] if schema["identifier"] else None
    result = {}

    if not time_cols:
        return {"status": "no_temporal_column"}

    time_col = time_cols[0]
    if time_col not in df.columns:
        return {"status": "temporal_column_not_found", "column": time_col}

    # Ensure datetime
    if not pd.api.types.is_datetime64_any_dtype(df[time_col]):
        df[time_col] = pd.to_datetime(df[time_col], errors="coerce")

    valid = df[time_col].dropna()
    if len(valid) == 0:
        return {"status": "no_valid_dates"}

    result["observation_start"] = str(valid.min())
    result["observation_end"] = str(valid.max())
    result["n_months"] = int(valid.nunique())

    # Cohort vintage info
    cohort_cols = [c for c in time_cols if any(
        kw in c.lower() for kw in ["activation", "cohort", "signup", "created", "start"]
    )]
    if cohort_cols and cohort_cols[0] in df.columns:
        act_col = cohort_cols[0]
        if not pd.api.types.is_datetime64_any_dtype(df[act_col]):
            df[act_col] = pd.to_datetime(df[act_col], errors="coerce")

        act_valid = df[act_col].dropna()
        if len(act_valid) > 0:
            result["cohort_column"] = act_col
            result["n_cohort_vintages"] = int(act_valid.nunique())
            max_depth_days = (valid.max() - act_valid.min()).days
            result["max_observation_depth_months"] = round(max_depth_days / 30, 1)
            result["sufficient_for_retention"] = (
                result["n_cohort_vintages"] >= 6 and
                result["max_observation_depth_months"] >= 12
            )

    return result


def test_activity_flag(df: pd.DataFrame, schema: dict) -> dict:
    """
    Test whether status/activity flags are point-in-time or retroactively stamped.
    Prior deal lesson: ACTIVE_LOGO was static across all months per logo.
    """
    status_cols = schema.get("status", [])
    id_col = schema["identifier"][0] if schema["identifier"] else None
    time_col = schema["temporal"][0] if schema.get("temporal") else None

    if not status_cols or not id_col or not time_col:
        return {"status": "not_testable", "reason": "requires status + id + time columns"}

    results = {}
    for col in status_cols[:2]:  # Cap at 2
        if col not in df.columns:
            continue

        status_per_logo = df.groupby(id_col)[col].nunique()
        n_transitioning = int((status_per_logo > 1).sum())
        n_static = int((status_per_logo == 1).sum())
        total = n_transitioning + n_static

        is_point_in_time = n_transitioning > 0

        results[col] = {
            "is_point_in_time": is_point_in_time,
            "n_transitioning_logos": n_transitioning,
            "n_static_logos": n_static,
            "total_logos": total,
            "pct_transitioning": round(n_transitioning / total * 100, 1) if total > 0 else 0,
            "implication": (
                "Gross/net churn decomposition AVAILABLE"
                if is_point_in_time
                else "Activity flag is STATIC (retroactively stamped). "
                     "Gross/net churn decomposition BLOCKED. "
                     "Request point-in-time activity data."
            ),
        }

    return results


def scan_outliers(df: pd.DataFrame, schema: dict, iqr_multiplier: float = 5.0) -> list:
    """
    Flag extreme outliers in numeric columns.
    Does NOT remove them — in M&A data, outliers are often whale customers.
    """
    results = []
    numeric_cats = ["revenue", "profit", "balance", "activity", "cost"]

    for cat in numeric_cats:
        for col in schema.get(cat, []):
            if col not in df.columns:
                continue
            series = df[col].dropna()
            if len(series) == 0:
                continue

            q1 = float(series.quantile(0.25))
            q3 = float(series.quantile(0.75))
            iqr = q3 - q1

            if iqr <= 0:
                continue

            lower = q1 - iqr_multiplier * iqr
            upper = q3 + iqr_multiplier * iqr
            n_outliers = int(((series < lower) | (series > upper)).sum())

            if n_outliers > 0:
                results.append({
                    "column": col,
                    "n_outliers": n_outliers,
                    "pct_outliers": round(n_outliers / len(series) * 100, 3),
                    "iqr_multiplier": iqr_multiplier,
                    "range": f"[{lower:.2f}, {upper:.2f}]",
                    "note": "NOT removed — may be whale customers. Document for Corp Dev Manager.",
                })

    return results


# ---------------------------------------------------------------------------
# Step 1h: Cube-to-P&L Reconciliation
# ---------------------------------------------------------------------------

def reconcile_to_pl(
    df: pd.DataFrame,
    schema: dict,
    seller_pl: dict,
    revenue_denominator_override: str = None,
) -> dict:
    """
    Compare cube aggregate revenue/GP by period to seller model P&L.

    Uses resolved aggregate revenue (same three-tier logic as rest of repo),
    union-of-periods detail, and weighted gap as primary gate metric.

    seller_pl format:
        {
            "2023-01": {"revenue": 1234567, "gross_profit": 456789},
            "2023-02": {"revenue": 1300000},
            ...
        }
    Keys are period strings (YYYY-MM preferred). Values are dicts with at least
    'revenue'. Optional: 'gross_profit'.

    Returns reconciliation result with expanded statuses.
    """
    # Lazy import to avoid circular dependency (cube_segment imports cube_ingest)
    from phase05.cube_segment import resolve_revenue_denominator

    time_cols = schema.get("temporal", [])
    rev_cols = [c for c in schema.get("revenue", []) if c in df.columns]
    gp_cols = schema.get("profit", [])

    if not time_cols or not rev_cols:
        return {
            "status": "missing_recon_columns",
            "revenue_denominator_status": None,
            "revenue_denominator_column": None,
            "n_periods_matched": 0,
            "n_periods_cube_only": 0,
            "n_periods_pl_only": 0,
            "weighted_gap_pct": None,
            "avg_gap_pct": None,
            "median_gap_pct": None,
            "max_gap_pct": None,
            "detail": [],
        }

    if not seller_pl:
        return {
            "status": "empty_seller_pl",
            "revenue_denominator_status": None,
            "revenue_denominator_column": None,
            "n_periods_matched": 0,
            "n_periods_cube_only": 0,
            "n_periods_pl_only": 0,
            "weighted_gap_pct": None,
            "avg_gap_pct": None,
            "median_gap_pct": None,
            "max_gap_pct": None,
            "detail": [],
        }

    time_col = time_cols[0]
    gp_col = gp_cols[0] if gp_cols else None

    # Resolve revenue denominator using same three-tier logic as rest of repo
    denom_info = resolve_revenue_denominator(rev_cols, revenue_denominator_override)

    if denom_info["status"] == "ambiguous_requires_override":
        return {
            "status": "ambiguous_revenue_denominator",
            "revenue_denominator_status": denom_info["status"],
            "revenue_denominator_column": None,
            "revenue_columns_detected": denom_info["revenue_columns_detected"],
            "n_periods_matched": 0,
            "n_periods_cube_only": 0,
            "n_periods_pl_only": 0,
            "weighted_gap_pct": None,
            "avg_gap_pct": None,
            "median_gap_pct": None,
            "max_gap_pct": None,
            "detail": [],
            "recommendation": (
                "Cube has both aggregate and component revenue columns. "
                "Pass --revenue-denominator <column> to resolve ambiguity."
            ),
        }

    # Ensure datetime
    if time_col in df.columns and not pd.api.types.is_datetime64_any_dtype(df[time_col]):
        df[time_col] = pd.to_datetime(df[time_col], errors="coerce")

    # Aggregate cube by period using resolved revenue denominator
    df_valid = df.dropna(subset=[time_col])
    df_valid = df_valid.copy()
    df_valid["_period"] = df_valid[time_col].dt.to_period("M").astype(str)

    # Compute cube revenue per period using resolved denominator
    if denom_info["status"] == "summed_components":
        # Sum all component columns
        df_valid["_cube_rev"] = df_valid[rev_cols].sum(axis=1)
    else:
        denom_col = denom_info["denominator_column"]
        df_valid["_cube_rev"] = df_valid[denom_col]

    agg_dict = {"_cube_rev": "sum"}
    if gp_col and gp_col in df.columns:
        agg_dict[gp_col] = "sum"

    id_col = schema["identifier"][0] if schema.get("identifier") else None
    if id_col and id_col in df.columns:
        agg_dict[id_col] = "nunique"

    cube_agg = df_valid.groupby("_period").agg(agg_dict).reset_index()
    cube_periods = {row["_period"]: row for _, row in cube_agg.iterrows()}

    # Build union-of-periods detail
    pl_periods = set(seller_pl.keys())
    cube_period_keys = set(cube_periods.keys())
    all_periods = sorted(cube_period_keys | pl_periods)

    recon_rows = []
    for period in all_periods:
        in_cube = period in cube_period_keys
        in_pl = period in pl_periods

        if in_cube and in_pl:
            period_status = "matched"
        elif in_cube:
            period_status = "cube_only"
        else:
            period_status = "pl_only"

        cube_row = cube_periods.get(period)
        pl_entry = seller_pl.get(period, {})
        pl_rev = pl_entry.get("revenue")
        pl_gp = pl_entry.get("gross_profit")

        entry = {
            "period": period,
            "period_status": period_status,
            "cube_revenue": float(cube_row["_cube_rev"]) if cube_row is not None else None,
            "pl_revenue": pl_rev,
        }

        if id_col and cube_row is not None and id_col in cube_row.index:
            entry["cube_logos"] = int(cube_row[id_col])

        if entry["cube_revenue"] is not None and pl_rev is not None and pl_rev != 0:
            gap = entry["cube_revenue"] - pl_rev
            entry["gap_dollars"] = round(gap, 2)
            entry["gap_pct"] = round(gap / abs(pl_rev), 4)
        else:
            entry["gap_dollars"] = None
            entry["gap_pct"] = None

        if gp_col and cube_row is not None and gp_col in cube_row.index:
            entry["cube_gp"] = float(cube_row[gp_col])
            if pl_gp is not None and pl_gp != 0:
                gp_gap = float(cube_row[gp_col]) - pl_gp
                entry["gp_gap_dollars"] = round(gp_gap, 2)
                entry["gp_gap_pct"] = round(gp_gap / abs(pl_gp), 4)

        recon_rows.append(entry)

    # Summary statistics
    matched = [r for r in recon_rows if r["period_status"] == "matched" and r["gap_pct"] is not None]
    cube_only = [r for r in recon_rows if r["period_status"] == "cube_only"]
    pl_only = [r for r in recon_rows if r["period_status"] == "pl_only"]

    if matched:
        abs_gaps = [abs(r["gap_pct"]) for r in matched]
        avg_gap = sum(abs_gaps) / len(abs_gaps)
        max_gap = max(abs_gaps)
        median_gap = float(np.median(abs_gaps))

        # Weighted gap = sum(|cube_rev - pl_rev|) / sum(|pl_rev|) over matched periods
        sum_abs_gap = sum(abs(r["cube_revenue"] - r["pl_revenue"]) for r in matched)
        sum_abs_pl = sum(abs(r["pl_revenue"]) for r in matched if r["pl_revenue"])
        weighted_gap = (sum_abs_gap / sum_abs_pl) if sum_abs_pl > 0 else None
    else:
        avg_gap = max_gap = median_gap = weighted_gap = None

    # Status determination using weighted gap as primary gate metric
    if not matched and pl_only:
        final_status = "incompatible_periods"
        recommendation = (
            "Seller P&L provided but period keys do not match cube monthly "
            "periods (YYYY-MM). Redistribute annual/quarterly figures to "
            "monthly keys and re-run with --seller-pl."
        )
    elif not matched:
        final_status = "incompatible_periods"
        recommendation = "No overlapping periods between cube and seller P&L."
    elif pl_only and len(matched) < len(pl_periods) * 0.5:
        final_status = "partial_period_overlap"
        recommendation = (
            f"Only {len(matched)} of {len(pl_periods)} P&L periods matched. "
            "Cube may cover a subset of the business timeline."
        )
    elif weighted_gap is not None and weighted_gap > 0.10:
        final_status = "not_reconcilable"
        recommendation = (
            f"Weighted gap {weighted_gap:.1%} exceeds 10%. Stop and request "
            "clarification from target on cube coverage vs. P&L."
        )
    elif weighted_gap is not None and weighted_gap <= 0.10:
        final_status = "reconciled"
        if weighted_gap <= 0.02:
            recommendation = "Clean tie (<2% weighted gap). Proceed."
        elif weighted_gap <= 0.05:
            recommendation = (
                "Acceptable gap (2-5%). Document the source of the gap."
            )
        else:
            recommendation = (
                f"Elevated gap ({weighted_gap:.1%} weighted). Cube may exclude a material "
                "revenue stream. Document for Corp Dev Manager."
            )
    else:
        final_status = "not_reconcilable"
        recommendation = "Unable to compute reconciliation metrics."

    return {
        "status": final_status,
        "revenue_denominator_status": denom_info["status"],
        "revenue_denominator_column": denom_info.get("denominator_column"),
        "n_periods_matched": len(matched),
        "n_periods_cube_only": len(cube_only),
        "n_periods_pl_only": len(pl_only),
        "weighted_gap_pct": round(weighted_gap, 4) if weighted_gap is not None else None,
        "avg_gap_pct": round(avg_gap, 4) if avg_gap is not None else None,
        "max_gap_pct": round(max_gap, 4) if max_gap is not None else None,
        "median_gap_pct": round(median_gap, 4) if median_gap is not None else None,
        "threshold": final_status,  # backward compat alias
        "recommendation": recommendation,
        "detail": recon_rows,
    }


# ---------------------------------------------------------------------------
# Gate evaluation
# ---------------------------------------------------------------------------

def evaluate_gates(profile_report: dict) -> dict:
    """Evaluate Step 0 and Step 1 acceptance gates."""
    gates = OrderedDict()

    # Step 0 gates
    gates["column_inventory"] = len(profile_report.get("column_profiles", [])) > 0
    gates["columns_classified"] = (
        len(profile_report.get("schema", {}).get("unclassified", [])) == 0
        or profile_report.get("schema_override_used", False)
    )
    _grain = profile_report.get("grain", "unknown")
    _grain_str = _grain if isinstance(_grain, str) else _grain.get("grain", "unknown")
    gates["grain_identified"] = _grain_str not in ("unknown", "no_identifier")
    gates["types_coerced"] = True  # Always true if coercion ran (failures are documented)
    gates["sha256_computed"] = bool(profile_report.get("file_hash"))
    gates["schema_saved"] = True  # Will be saved by CLI

    # Step 1 gates
    cleaning = profile_report.get("row_cleaning", {})
    gates["placeholders_removed"] = "placeholders_removed" in cleaning
    gates["duplicates_handled"] = cleaning.get("duplicate_severity", "ok") != "CRITICAL"
    gates["missing_values_assessed"] = "missing_values" in profile_report

    seg = profile_report.get("segments", {})
    gates["segments_tabulated"] = bool(seg.get("distributions"))

    temporal = profile_report.get("temporal_coverage", {})
    gates["temporal_documented"] = temporal.get("status", "ok") != "no_temporal_column"

    # Gate passes only if the test ran AND produced column-level results.
    # {"status": "not_testable"} means the cube lacks status columns — surface
    # that as a gate failure so the human reviews it explicitly.
    activity_result = profile_report.get("activity_flag_test", {})
    gates["activity_flag_tested"] = (
        bool(activity_result) and activity_result.get("status") != "not_testable"
    )
    gates["outliers_scanned"] = "outliers" in profile_report

    # Reconciliation statuses:
    #   reconciled (pass), no_pl_data (pass — cube-only workflow),
    #   partial_period_overlap (fail), incompatible_periods (fail),
    #   not_reconcilable (fail), missing_recon_columns (fail),
    #   empty_seller_pl (fail), ambiguous_revenue_denominator (fail).
    _pl = profile_report.get("pl_reconciliation", {})
    _pl_status = _pl.get("status")
    gates["pl_reconciliation_completed"] = _pl_status in ("reconciled", "no_pl_data")

    # Human-visible warnings (underscore-prefixed so they don't affect boolean aggregation)
    if _pl_status == "no_pl_data":
        gates["_pl_warning"] = (
            "P&L reconciliation not performed — no seller P&L provided. "
            "Reconcile when seller model is available."
        )
    elif _pl_status == "incompatible_periods":
        gates["_pl_warning"] = (
            "P&L reconciliation failed — seller P&L period keys do not match "
            "cube monthly periods. Redistribute annual/quarterly figures to "
            "monthly YYYY-MM keys and re-run with --seller-pl."
        )
    elif _pl_status == "empty_seller_pl":
        gates["_pl_warning"] = (
            "P&L reconciliation failed — seller P&L file was provided but "
            "contained no data. Populate with monthly period entries and re-run."
        )
    elif _pl_status == "missing_recon_columns":
        gates["_pl_warning"] = (
            "P&L reconciliation failed — cube lacks temporal or revenue columns "
            "needed for period-level comparison."
        )
    elif _pl_status == "partial_period_overlap":
        gates["_pl_warning"] = (
            "P&L reconciliation failed — only partial period overlap between "
            "cube and seller P&L. Review coverage gap."
        )
    elif _pl_status == "ambiguous_revenue_denominator":
        gates["_pl_warning"] = (
            "P&L reconciliation failed — cube has both aggregate and component "
            "revenue columns. Pass --revenue-denominator <column> to resolve."
        )

    all_pass = all(v for k, v in gates.items() if not k.startswith("_"))
    gates["ALL_GATES_PASS"] = all_pass

    return gates


# ---------------------------------------------------------------------------
# Master pipeline
# ---------------------------------------------------------------------------

def run_intake(
    filepath: str,
    schema_override: dict = None,
    min_segment_pop: int = 200,
    seller_pl: dict = None,
    sheet: str = None,
    revenue_denominator_override: str = None,
) -> dict:
    """
    Run the full Step 0 + Step 1 pipeline.

    Returns a comprehensive profile report dict.
    """
    report = OrderedDict()

    # File metadata
    report["file"] = filepath
    report["file_hash"] = file_sha256(filepath)
    report["file_size_mb"] = round(os.path.getsize(filepath) / 1e6, 2)

    # Load
    print(f"Loading {filepath}...")
    df = load_cube(filepath, sheet=sheet)
    report["raw_rows"] = len(df)
    report["raw_columns"] = len(df.columns)
    print(f"  {len(df):,} rows × {len(df.columns)} columns")

    # Step 0a: Column profiling
    print("Step 0a: Column profiling...")
    report["column_profiles"] = profile_columns(df)

    # Step 0b: Column classification (two-pass: data inference → keyword refinement)
    print("Step 0b: Column classification...")
    schema = classify_columns(df, schema_override)
    report["schema_override_used"] = schema_override is not None

    # Extract and report classification detail
    classification_detail = schema.pop("_classification_detail", {})
    report["schema"] = schema
    report["classification_detail"] = classification_detail

    # Report classification summary
    for cat in ANALYTICAL_CATEGORIES + ["unclassified"]:
        cols = schema.get(cat, [])
        if cols:
            print(f"  {cat}: {cols}")

    # Flag disagreements and low-confidence items for review
    review_items = []
    for col, detail in classification_detail.items():
        if "disagreement" in detail:
            review_items.append(f"  ⚠ {col}: {detail['disagreement']}")
        elif detail.get("method") == "unresolved" and "suggestion" in detail:
            review_items.append(f"  ? {col}: {detail['suggestion']}")

    if review_items:
        print(f"\n  Classification review ({len(review_items)} items needing attention):")
        for item in review_items:
            print(item)
        report["classification_review"] = review_items

    # Gating check: minimum viable cube
    if not schema["identifier"]:
        report["gating_failure"] = "No customer identifier column found."
        report["recommendation"] = "Request cube with a customer/logo ID column."
        return report

    # Step 0c: Grain detection
    print("Step 0c: Grain detection...")
    _grain_result = detect_grain(df, schema)
    # Store grain as top-level string (canonical) plus detail dict for diagnostics
    report["grain"] = _grain_result["grain"]
    report["grain_detail"] = _grain_result
    print(f"  Grain: {report['grain']} — {_grain_result['detail']}")

    # Pipeline status: set early; updated to "completed" at end of run_intake
    SUPPORTED_GRAINS = {"long_format_monthly"}
    if report["grain"] not in SUPPORTED_GRAINS:
        report["pipeline_status"] = f"unsupported_grain_{report['grain']}"
        print(f"  ⚠ Unsupported grain '{report['grain']}' — downstream analysis will not run.")
    else:
        report["pipeline_status"] = "in_progress"

    # Step 0d: Type coercion
    print("Step 0d: Type coercion...")
    report["type_coercion"] = coerce_types(df, schema)
    if report["type_coercion"]:
        for col, info in report["type_coercion"].items():
            if info["coerced_nulls"] > 0:
                print(f"  ⚠ {col}: {info['coerced_nulls']} values coerced to NaN")

    # Step 0e: Fingerprint (already computed above)
    print(f"Step 0e: SHA-256 = {report['file_hash'][:16]}...")

    # Step 1a: Row cleaning
    print("Step 1a: Row cleaning...")
    report["row_cleaning"] = clean_rows(df, schema)
    rc = report["row_cleaning"]
    print(f"  {rc['original_rows']:,} → {rc['cleaned_rows']:,} rows "
          f"({rc['placeholders_removed']} placeholders, "
          f"{rc.get('duplicate_rows', 0)} duplicates)")

    # Step 1b: Missing values
    print("Step 1b: Missing value assessment...")
    report["missing_values"] = assess_missing_values(df)
    critical_missing = [m for m in report["missing_values"] if m["severity"] == "CRITICAL"]
    if critical_missing:
        print(f"  ⚠ CRITICAL null rates: {[m['column'] for m in critical_missing]}")

    # Step 1c: Segment distribution
    print("Step 1c: Segment distribution...")
    report["segments"] = assess_segments(df, schema, min_population=min_segment_pop)
    for seg_col, seg_info in report["segments"].get("distributions", {}).items():
        thin = seg_info.get("thin_segments", [])
        if thin:
            print(f"  ⚠ {seg_col}: thin segments (<{min_segment_pop} logos): {thin}")

    # Step 1d: Temporal coverage
    print("Step 1d: Temporal coverage...")
    report["temporal_coverage"] = assess_temporal_coverage(df, schema)
    tc = report["temporal_coverage"]
    if "observation_start" in tc:
        print(f"  {tc['observation_start']} — {tc['observation_end']} ({tc['n_months']} months)")
        if "sufficient_for_retention" in tc:
            status = "✓" if tc["sufficient_for_retention"] else "⚠ INSUFFICIENT"
            print(f"  Retention curve fitness: {status}")

    # Step 1e: Activity flag test
    print("Step 1e: Activity flag test...")
    report["activity_flag_test"] = test_activity_flag(df, schema)
    for col, info in report["activity_flag_test"].items():
        if col in ("status", "not_testable", "reason"):
            continue
        status = "point-in-time ✓" if info.get("is_point_in_time") else "STATIC ⚠"
        print(f"  {col}: {status}")

    # Step 1f: Outlier scan
    print("Step 1f: Outlier scan...")
    report["outliers"] = scan_outliers(df, schema)
    if report["outliers"]:
        for o in report["outliers"]:
            print(f"  {o['column']}: {o['n_outliers']} extreme outliers (NOT removed)")

    # Step 1h: Cube-to-P&L reconciliation
    if seller_pl is not None and not seller_pl:
        # File was explicitly provided but parsed to empty — fail, don't silently skip
        report["pl_reconciliation"] = {
            "status": "empty_seller_pl",
            "recommendation": (
                "Seller P&L file was provided but contained no period data. "
                "Populate the JSON with {\"YYYY-MM\": {\"revenue\": ...}} entries "
                "and re-run with --seller-pl."
            ),
        }
        print("Step 1h: Cube-to-P&L reconciliation — FAILED (seller P&L file is empty)")
    elif seller_pl:
        print("Step 1h: Cube-to-P&L reconciliation...")
        report["pl_reconciliation"] = reconcile_to_pl(
            df, schema, seller_pl,
            revenue_denominator_override=revenue_denominator_override,
        )
        recon = report["pl_reconciliation"]
        if recon["avg_gap_pct"] is not None:
            print(f"  Avg gap: {recon['avg_gap_pct']:.1%}  |  Max gap: {recon['max_gap_pct']:.1%}")
            print(f"  Threshold: {recon['threshold']}")
            if recon["threshold"] in ("elevated", "stop"):
                print(f"  ⚠ {recon['recommendation']}")
        else:
            print(f"  {recon['recommendation']}")
    else:
        report["pl_reconciliation"] = {
            "status": "no_pl_data",
            "recommendation": "No seller P&L provided. Pass --seller-pl for reconciliation.",
        }
        print("Step 1h: Cube-to-P&L reconciliation — skipped (no --seller-pl provided)")

    # Gate evaluation
    print("\nGate evaluation...")
    report["gates"] = evaluate_gates(report)
    for gate, status in report["gates"].items():
        if gate == "ALL_GATES_PASS":
            marker = "✓ ALL PASS" if status else "✗ GATES FAILED"
            print(f"  {marker}")
        elif gate.startswith("_"):
            print(f"  ⚠ {status}")
        else:
            marker = "✓" if status else "✗"
            print(f"  {marker} {gate}")

    # Summary
    report["summary"] = {
        "rows_after_cleaning": rc["cleaned_rows"],
        "columns": report["raw_columns"],
        "grain": report["grain"],
        "n_segments": sum(
            info["n_segments"]
            for info in report["segments"].get("distributions", {}).values()
        ),
        "critical_issues": (
            len(critical_missing) +
            (1 if rc.get("duplicate_severity") == "CRITICAL" else 0)
        ),
        "gates_pass": report["gates"]["ALL_GATES_PASS"],
    }

    # Finalize pipeline_status
    if report.get("pipeline_status") == "in_progress":
        report["pipeline_status"] = "completed"

    return report


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Phase 0.5 Cube Intake & Data Quality Assessment"
    )
    parser.add_argument("filepath", help="Path to cube file (CSV, TSV, CSV.gz, XLSX, XLS, Parquet)")
    parser.add_argument("--schema", help="Path to schema override JSON (optional)")
    parser.add_argument("--output-dir", default=".", help="Directory for output files")
    parser.add_argument("--min-segment-pop", type=int, default=200,
                        help="Minimum logo count for viable segments")
    parser.add_argument("--seller-pl", default=None,
                        help="Path to seller model P&L JSON for reconciliation "
                             "(format: {period: {revenue: X, gross_profit: Y}})")
    parser.add_argument("--sheet", default=None,
                        help="Sheet name to load from multi-sheet Excel workbooks. "
                             "If omitted, loads the first sheet (with a warning if "
                             "multiple sheets exist).")
    parser.add_argument("--revenue-denominator", default=None,
                        help="Override revenue denominator column name for reconciliation "
                             "(resolves ambiguous_revenue_denominator when both aggregate "
                             "and component revenue columns exist).")

    args = parser.parse_args()

    # Load schema override if provided
    schema_override = None
    if args.schema:
        with open(args.schema) as f:
            schema_override = json.load(f)

    # Load seller P&L if provided
    seller_pl = None
    if args.seller_pl:
        with open(args.seller_pl) as f:
            seller_pl = json.load(f)

    # Run pipeline
    report = run_intake(
        args.filepath,
        schema_override=schema_override,
        min_segment_pop=args.min_segment_pop,
        seller_pl=seller_pl,
        sheet=args.sheet,
        revenue_denominator_override=args.revenue_denominator,
    )

    # Save outputs
    os.makedirs(args.output_dir, exist_ok=True)

    profile_path = os.path.join(args.output_dir, "cube_profile.json")
    with open(profile_path, "w") as f:
        json.dump(report, f, indent=2, default=str)
    print(f"\nProfile saved: {profile_path}")

    schema_path = os.path.join(args.output_dir, "schema.json")
    with open(schema_path, "w") as f:
        json.dump(report.get("schema", {}), f, indent=2)
    print(f"Schema saved: {schema_path}")


if __name__ == "__main__":
    main()

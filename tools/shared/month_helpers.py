"""
month_helpers.py — Canonical month arithmetic for supported monthly cubes.

Extracted from cube_retention.py so that both retention (Step 3) and
unit economics (Step 4) import the same helpers. Locked Decision #52/#60.

Contract:
  - Calendar month buckets via pd.Period("M")
  - Day-of-month is ignored
  - Same calendar month => 0
  - 2024-01-31 -> 2024-03-01 => 2
"""

import pandas as pd


def to_month_period(series) -> pd.Series:
    """Convert a date-like Series to monthly periods (calendar month buckets)."""
    dt = pd.to_datetime(series, errors="coerce")
    return dt.dt.to_period("M")


def month_diff(end_series, start_series) -> pd.Series:
    """
    Calendar month difference between two date-like Series.

    This is a month-bucket contract, not elapsed-full-months:
      - same calendar month => 0
      - 2024-01-31 -> 2024-03-01 => 2
      - day-of-month is ignored
    """
    end_m = to_month_period(end_series)
    start_m = to_month_period(start_series)
    return (end_m.astype("int64") - start_m.astype("int64")).astype("Int64")


def month_diff_scalar(end_date, start_date) -> int:
    """Scalar version of month_diff for single date pairs."""
    end_p = pd.Timestamp(end_date).to_period("M")
    start_p = pd.Timestamp(start_date).to_period("M")
    return (end_p - start_p).n

"""
conftest.py — Shared fixtures for Phase 0.5 tool tests.

Generates synthetic cubes representing different deal archetypes,
including shapes the pipeline was NOT designed around (holdout set).

Training archetypes (pipeline was built on these):
  - Payments/Deposits (Rhino-like): logo×month, ICP segments, balance/revenue cols
  - SaaS (Finish-like): wide-format or logo×month, MRR, plan tiers

Holdout archetypes (pipeline must generalize to these):
  - Marketplace: buyer_id, seller_id, gmv, take_rate
  - Lending: loan_id, origination_date, principal, default_flag
  - Opaque columns: col_A, col_B, metric_1 — no keyword hints
  - Ad-tech: impressions, clicks, cpm, advertiser_id
  - Minimal: just customer_id, date, and one spend column
"""

import os
import tempfile

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def tmp_dir():
    """Temporary directory for test outputs."""
    with tempfile.TemporaryDirectory() as d:
        yield d


# ---------------------------------------------------------------------------
# Training-distribution cubes (pipeline was built on similar shapes)
# ---------------------------------------------------------------------------

@pytest.fixture
def payments_cube(tmp_dir):
    """Rhino-like: logo×month panel with ICP segments, balances, revenue."""
    np.random.seed(42)
    n_logos = 500
    n_months = 18

    logos = [f"LOGO_{i:04d}" for i in range(n_logos)]
    months = pd.date_range("2024-01-01", periods=n_months, freq="MS")
    segments = np.random.choice(["Enterprise", "Mid-Market", "SMB"], size=n_logos, p=[0.1, 0.3, 0.6])

    rows = []
    for i, logo in enumerate(logos):
        activation = months[np.random.randint(0, min(6, n_months))]
        is_active = np.random.random() > 0.15
        for month in months:
            if month < activation:
                continue
            if not is_active and month > months[n_months // 2]:
                continue
            rows.append({
                "LOGO_BUSINESS_ID": logo,
                "MONTH": month,
                "ACTIVATION_MONTH": activation,
                "ICP_CATEGORY": segments[i],
                "TOTAL_CHECKING_BALANCE": max(0, np.random.normal(50000, 30000)),
                "TOTAL_TREASURY_BALANCE": max(0, np.random.normal(200000, 150000)) if np.random.random() > 0.85 else 0,
                "CHECKING_REVENUE": max(0, np.random.normal(150, 80)),
                "CREDIT_CARD_NET_REVENUE": max(0, np.random.normal(50, 40)),
                "OVERALL_GROSS_PROFIT": max(0, np.random.normal(180, 90)),
                "SETTLED_CARD_SPEND": max(0, np.random.normal(5000, 3000)),
                "ACTIVE_LOGO": is_active,
            })

    df = pd.DataFrame(rows)
    path = os.path.join(tmp_dir, "payments_cube.csv")
    df.to_csv(path, index=False)
    return path


@pytest.fixture
def saas_cube(tmp_dir):
    """Finish-like: logo×month with MRR, plan tiers, subscription/usage split."""
    np.random.seed(43)
    n_logos = 600
    n_months = 24

    logos = [f"CUST_{i:05d}" for i in range(n_logos)]
    months = pd.date_range("2023-06-01", periods=n_months, freq="MS")
    plans = np.random.choice(["Solo", "Essentials", "Growth", "Scale"],
                             size=n_logos, p=[0.3, 0.35, 0.25, 0.1])

    rows = []
    for i, logo in enumerate(logos):
        signup = months[np.random.randint(0, min(8, n_months))]
        churned_month = None
        if np.random.random() < 0.2:
            churned_month = signup + pd.DateOffset(months=np.random.randint(2, 15))

        base_mrr = {"Solo": 49, "Essentials": 149, "Growth": 499, "Scale": 1299}[plans[i]]

        for month in months:
            if month < signup:
                continue
            if churned_month and month >= churned_month:
                continue
            mrr = base_mrr * np.random.uniform(0.9, 1.1)
            usage = mrr * np.random.uniform(0.05, 0.25)
            rows.append({
                "customer_id": logo,
                "month": month,
                "signup_date": signup,
                "plan_tier": plans[i],
                "mrr": round(mrr, 2),
                "usage_revenue": round(usage, 2),
                "total_revenue": round(mrr + usage, 2),
                "seats": np.random.choice([1, 2, 3, 5, 10], p=[0.4, 0.25, 0.15, 0.15, 0.05]),
            })

    df = pd.DataFrame(rows)
    path = os.path.join(tmp_dir, "saas_cube.csv")
    df.to_csv(path, index=False)
    return path


# ---------------------------------------------------------------------------
# Holdout cubes (pipeline was NOT built on these shapes)
# ---------------------------------------------------------------------------

@pytest.fixture
def marketplace_cube(tmp_dir):
    """Two-sided marketplace: buyer/seller IDs, GMV, take rate."""
    np.random.seed(44)
    n_sellers = 300
    n_months = 12

    sellers = [f"SELLER_{i:04d}" for i in range(n_sellers)]
    months = pd.date_range("2024-01-01", periods=n_months, freq="MS")

    rows = []
    for seller in sellers:
        join_month = months[np.random.randint(0, min(4, n_months))]
        active = np.random.random() > 0.1
        for month in months:
            if month < join_month:
                continue
            if not active and month > months[n_months // 2]:
                continue
            gmv = max(0, np.random.lognormal(8, 1.5))
            take_rate = np.random.uniform(0.05, 0.20)
            rows.append({
                "seller_id": seller,
                "period": month,
                "gmv": round(gmv, 2),
                "take_rate_revenue": round(gmv * take_rate, 2),
                "orders": np.random.poisson(20),
                "unique_buyers": np.random.poisson(15),
                "category": np.random.choice(["Electronics", "Home", "Fashion", "Food"]),
                "region": np.random.choice(["US-East", "US-West", "EU", "APAC"]),
            })

    df = pd.DataFrame(rows)
    path = os.path.join(tmp_dir, "marketplace_cube.csv")
    df.to_csv(path, index=False)
    return path


@pytest.fixture
def lending_cube(tmp_dir):
    """Lending portfolio: loan-level with origination, principal, default flag."""
    np.random.seed(45)
    n_loans = 400
    n_months = 24

    loans = [f"LOAN_{i:05d}" for i in range(n_loans)]
    months = pd.date_range("2023-01-01", periods=n_months, freq="MS")

    rows = []
    for loan in loans:
        origination = months[np.random.randint(0, min(10, n_months))]
        principal = np.random.lognormal(10, 0.8)
        defaulted = np.random.random() < 0.08
        default_month = origination + pd.DateOffset(months=np.random.randint(3, 18)) if defaulted else None

        for month in months:
            if month < origination:
                continue
            if default_month and month > default_month:
                continue
            remaining = principal * max(0, 1 - (month - origination).days / (365 * 3))
            rows.append({
                "loan_id": loan,
                "observation_month": month,
                "origination_date": origination,
                "principal_outstanding": round(remaining, 2),
                "interest_income": round(remaining * 0.005, 2),
                "provision_for_losses": round(remaining * 0.001, 2),
                "delinquency_status": "default" if (default_month and month >= default_month) else "current",
                "loan_type": np.random.choice(["term", "revolving", "line_of_credit"]),
                "borrower_segment": np.random.choice(["prime", "near_prime", "subprime"],
                                                      p=[0.5, 0.35, 0.15]),
            })

    df = pd.DataFrame(rows)
    path = os.path.join(tmp_dir, "lending_cube.csv")
    df.to_csv(path, index=False)
    return path


@pytest.fixture
def opaque_cube(tmp_dir):
    """Deliberately unhelpful column names — no keyword hints at all."""
    np.random.seed(46)
    n_entities = 350
    n_months = 15

    rows = []
    for i in range(n_entities):
        entity_id = f"E{i:04d}"
        start = np.random.randint(0, min(5, n_months))
        active = np.random.random() > 0.12

        for m in range(start, n_months):
            if not active and m > n_months // 2:
                continue
            rows.append({
                "col_A": entity_id,
                "col_B": pd.Timestamp("2024-01-01") + pd.DateOffset(months=m),
                "col_C": np.random.choice(["X", "Y", "Z"]),
                "metric_1": max(0, np.random.normal(500, 200)),
                "metric_2": max(0, np.random.normal(100, 60)),
                "metric_3": max(0, np.random.normal(50, 30)),
                "flag_1": active,
            })

    df = pd.DataFrame(rows)
    path = os.path.join(tmp_dir, "opaque_cube.csv")
    df.to_csv(path, index=False)
    return path


@pytest.fixture
def minimal_cube(tmp_dir):
    """Absolute minimum: customer_id, date, one spend column. Nothing else."""
    np.random.seed(47)
    n_customers = 200
    n_months = 12

    rows = []
    for i in range(n_customers):
        cid = f"C{i:03d}"
        for m in range(n_months):
            # Some customers stop appearing (natural churn)
            if np.random.random() < 0.03 * m:
                break
            rows.append({
                "id": cid,
                "dt": pd.Timestamp("2024-01-01") + pd.DateOffset(months=m),
                "spend": round(max(0, np.random.normal(300, 150)), 2),
            })

    df = pd.DataFrame(rows)
    path = os.path.join(tmp_dir, "minimal_cube.csv")
    df.to_csv(path, index=False)
    return path


# ---------------------------------------------------------------------------
# Oracle fixtures (hand-worked finance tests)
# ---------------------------------------------------------------------------

@pytest.fixture
def oracle1_survival_cube(tmp_dir):
    """
    Oracle 1 — Right-Censored Cohort Survival

    10 logos, 3 monthly vintages (Jan/Feb/Mar 2024). Observation window ends Mar 31 2024.
    Churned logos appear as active in their last active month, then with is_active=False
    in the following month (point-in-time activity flag method).

    Expected survival curve:
      MOB 0: n_eligible=10, n_retained=10, survival=1.000
      MOB 1: n_eligible=7,  n_retained=5,  survival=0.714
      MOB 2: n_eligible=4,  n_retained=2,  survival=0.500
    """
    rows = [
        # Logo A — Jan vintage, active through Mar
        {"logo_id": "A", "month": pd.Timestamp("2024-01-01"), "is_active": True,  "revenue": 100},
        {"logo_id": "A", "month": pd.Timestamp("2024-02-01"), "is_active": True,  "revenue": 100},
        {"logo_id": "A", "month": pd.Timestamp("2024-03-01"), "is_active": True,  "revenue": 100},
        # Logo B — Jan vintage, churned during (0,1]: active Jan, inactive Feb
        {"logo_id": "B", "month": pd.Timestamp("2024-01-01"), "is_active": True,  "revenue": 100},
        {"logo_id": "B", "month": pd.Timestamp("2024-02-01"), "is_active": False, "revenue": 0},
        # Logo C — Jan vintage, active through Mar
        {"logo_id": "C", "month": pd.Timestamp("2024-01-01"), "is_active": True,  "revenue": 100},
        {"logo_id": "C", "month": pd.Timestamp("2024-02-01"), "is_active": True,  "revenue": 100},
        {"logo_id": "C", "month": pd.Timestamp("2024-03-01"), "is_active": True,  "revenue": 100},
        # Logo D — Jan vintage, churned during (1,2]: active Jan+Feb, inactive Mar
        {"logo_id": "D", "month": pd.Timestamp("2024-01-01"), "is_active": True,  "revenue": 100},
        {"logo_id": "D", "month": pd.Timestamp("2024-02-01"), "is_active": True,  "revenue": 100},
        {"logo_id": "D", "month": pd.Timestamp("2024-03-01"), "is_active": False, "revenue": 0},
        # Logo E — Feb vintage, active through Mar
        {"logo_id": "E", "month": pd.Timestamp("2024-02-01"), "is_active": True,  "revenue": 100},
        {"logo_id": "E", "month": pd.Timestamp("2024-03-01"), "is_active": True,  "revenue": 100},
        # Logo F — Feb vintage, active through Mar
        {"logo_id": "F", "month": pd.Timestamp("2024-02-01"), "is_active": True,  "revenue": 100},
        {"logo_id": "F", "month": pd.Timestamp("2024-03-01"), "is_active": True,  "revenue": 100},
        # Logo G — Feb vintage, churned during (0,1]: active Feb, inactive Mar
        {"logo_id": "G", "month": pd.Timestamp("2024-02-01"), "is_active": True,  "revenue": 100},
        {"logo_id": "G", "month": pd.Timestamp("2024-03-01"), "is_active": False, "revenue": 0},
        # Logo H — Mar vintage, active
        {"logo_id": "H", "month": pd.Timestamp("2024-03-01"), "is_active": True,  "revenue": 100},
        # Logo I — Mar vintage, active
        {"logo_id": "I", "month": pd.Timestamp("2024-03-01"), "is_active": True,  "revenue": 100},
        # Logo J — Mar vintage, active
        {"logo_id": "J", "month": pd.Timestamp("2024-03-01"), "is_active": True,  "revenue": 100},
    ]
    df = pd.DataFrame(rows)
    path = os.path.join(tmp_dir, "oracle1_survival.csv")
    df.to_csv(path, index=False)
    return path


@pytest.fixture
def oracle2a_multirev_cube(tmp_dir):
    """
    Oracle 2a — Multi-Revenue Margin (Disjoint Components)
    5 logos, single period. Two revenue columns (neither in allowlist), no GP column.
    Expected: revenue_denominator_status="summed_components", gp_margin=0.80.
    """
    rows = [
        {"logo_id": "A", "month": pd.Timestamp("2024-01-01"),
         "rev_processing": 100, "rev_interchange": 50, "gp": 120},
        {"logo_id": "B", "month": pd.Timestamp("2024-01-01"),
         "rev_processing": 200, "rev_interchange": 100, "gp": 240},
        {"logo_id": "C", "month": pd.Timestamp("2024-01-01"),
         "rev_processing": 150, "rev_interchange": 75, "gp": 180},
        {"logo_id": "D", "month": pd.Timestamp("2024-01-01"),
         "rev_processing": 80, "rev_interchange": 40, "gp": 96},
        {"logo_id": "E", "month": pd.Timestamp("2024-01-01"),
         "rev_processing": 120, "rev_interchange": 60, "gp": 144},
    ]
    df = pd.DataFrame(rows)
    path = os.path.join(tmp_dir, "oracle2a_multirev.csv")
    df.to_csv(path, index=False)
    return path


@pytest.fixture
def oracle2b_multirev_with_aggregate(tmp_dir):
    """
    Oracle 2b — Multi-Revenue Margin (Ambiguous: Aggregate + Components)
    Same as 2a but adds total_revenue = rev_processing + rev_interchange.
    Expected: revenue_denominator_status="ambiguous_requires_override", gp_margin=None.
    """
    rows = [
        {"logo_id": "A", "month": pd.Timestamp("2024-01-01"),
         "rev_processing": 100, "rev_interchange": 50, "total_revenue": 150, "gp": 120},
        {"logo_id": "B", "month": pd.Timestamp("2024-01-01"),
         "rev_processing": 200, "rev_interchange": 100, "total_revenue": 300, "gp": 240},
        {"logo_id": "C", "month": pd.Timestamp("2024-01-01"),
         "rev_processing": 150, "rev_interchange": 75, "total_revenue": 225, "gp": 180},
        {"logo_id": "D", "month": pd.Timestamp("2024-01-01"),
         "rev_processing": 80, "rev_interchange": 40, "total_revenue": 120, "gp": 96},
        {"logo_id": "E", "month": pd.Timestamp("2024-01-01"),
         "rev_processing": 120, "rev_interchange": 60, "total_revenue": 180, "gp": 144},
    ]
    df = pd.DataFrame(rows)
    path = os.path.join(tmp_dir, "oracle2b_multirev.csv")
    df.to_csv(path, index=False)
    return path


@pytest.fixture
def oracle3_wide_format_cube(tmp_dir):
    """
    Oracle 3 — Wide-Format Detection + Graceful Failure
    Columns: customer_id, rev_2024_01, rev_2024_02, rev_2024_03. No period column.
    Expected: grain="wide_format", pipeline_status="unsupported_grain_wide_format".
    """
    rows = []
    for i in range(20):
        rows.append({
            "customer_id": f"C{i:03d}",
            "rev_2024_01": 100 + i,
            "rev_2024_02": 110 + i,
            "rev_2024_03": 105 + i,
            "rev_2024_04": 115 + i,
            "rev_2024_05": 108 + i,
            "rev_2024_06": 112 + i,
            "rev_2024_07": 120 + i,
        })
    df = pd.DataFrame(rows)
    path = os.path.join(tmp_dir, "oracle3_wide.csv")
    df.to_csv(path, index=False)
    return path


@pytest.fixture
def oracle4_contract_level_cube(tmp_dir):
    """
    Oracle 4 — Contract-Level Detection + Graceful Failure
    Columns: customer_id, contract_id, start_date, end_date, contract_value.
    Expected: grain="contract_level", pipeline_status="unsupported_grain_contract_level".
    """
    rows = []
    for i in range(20):
        rows.append({
            "customer_id": f"C{i:03d}",
            "contract_id": f"K{i:04d}",
            "start_date": "2024-01-01",
            "end_date": "2025-01-01",
            "contract_value": 10000 + i * 500,
        })
    df = pd.DataFrame(rows)
    path = os.path.join(tmp_dir, "oracle4_contract.csv")
    df.to_csv(path, index=False)
    return path

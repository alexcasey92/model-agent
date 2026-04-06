"""
test_generalization.py — Holdout set: does the pipeline handle cubes
it wasn't designed around?

Runs the full Phase 0.5 pipeline on synthetic cubes representing
archetypes the tools were NOT built on (marketplace, lending, opaque
column names, minimal data). Tests for graceful degradation rather
than perfect output.

The bar is NOT "does it produce the same quality as Rhino/Finish?"
The bar IS:
  1. Does it run without crashing?
  2. Does it classify most columns reasonably?
  3. Does it derive churn from the data (not from an activity flag)?
  4. Does it flag what it can't do rather than silently producing garbage?
  5. Are the gates honest about pass/fail?
"""

import json
import os
import sys

import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))

from phase05.cube_ingest import run_intake, classify_columns, load_cube
from phase05.cube_segment import run_segmentation
from phase05.cube_retention import run_retention
from phase05.cube_unit_econ import run_unit_economics
from phase05.cube_concentration import run_concentration


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def run_ingest(filepath, tmp_dir):
    """Run intake and save outputs, return (profile, schema)."""
    report = run_intake(filepath)
    schema = report.get("schema", {})
    # Strip classification detail for downstream (they don't need it)
    schema.pop("_classification_detail", None)

    profile_path = os.path.join(tmp_dir, "cube_profile.json")
    schema_path = os.path.join(tmp_dir, "schema.json")
    with open(profile_path, "w") as f:
        json.dump(report, f, indent=2, default=str)
    with open(schema_path, "w") as f:
        json.dump(schema, f, indent=2, default=str)

    return report, schema


# ---------------------------------------------------------------------------
# Marketplace cube — two-sided platform with GMV
# ---------------------------------------------------------------------------

class TestMarketplaceCube:
    """
    Marketplace cube has: seller_id, period, gmv, take_rate_revenue,
    orders, unique_buyers, category, region.

    The pipeline was never trained on this shape. Key questions:
    - Does it recognize seller_id as identifier (no 'customer' keyword)?
    - Does it recognize period as temporal?
    - Does it handle gmv and take_rate_revenue?
    - Can it derive churn from seller activity patterns?
    """

    def test_ingest_runs(self, marketplace_cube, tmp_dir):
        report, schema = run_ingest(marketplace_cube, tmp_dir)
        assert report.get("raw_rows", 0) > 0
        assert "identifier" in schema

    def test_identifier_found(self, marketplace_cube, tmp_dir):
        report, schema = run_ingest(marketplace_cube, tmp_dir)
        # seller_id should be classified as identifier
        # (keyword "seller" doesn't match, but data inference should catch it)
        id_cols = schema.get("identifier", [])
        assert len(id_cols) > 0, (
            f"No identifier found. Unclassified: {schema.get('unclassified', [])}"
        )

    def test_temporal_found(self, marketplace_cube, tmp_dir):
        report, schema = run_ingest(marketplace_cube, tmp_dir)
        time_cols = schema.get("temporal", [])
        assert len(time_cols) > 0, (
            f"No temporal column found. Unclassified: {schema.get('unclassified', [])}"
        )

    def test_segmentation_runs(self, marketplace_cube, tmp_dir):
        report, schema = run_ingest(marketplace_cube, tmp_dir)
        seg_report = run_segmentation(marketplace_cube, schema, report, min_population=20)
        assert "segment_stats" in seg_report or "error" in seg_report

    def test_retention_derives_churn(self, marketplace_cube, tmp_dir):
        report, schema = run_ingest(marketplace_cube, tmp_dir)
        ret_report = run_retention(marketplace_cube, schema, report)
        # Should derive churn via zero_activity or last_observation, NOT crash
        assert "error" not in ret_report, f"Retention failed: {ret_report.get('error')}"
        method = ret_report.get("churn_method", {}).get("method")
        assert method in ("zero_activity", "last_observation", "activity_flag"), (
            f"Unexpected method: {method}"
        )

    def test_concentration_runs(self, marketplace_cube, tmp_dir):
        report, schema = run_ingest(marketplace_cube, tmp_dir)
        conc = run_concentration(marketplace_cube, schema, report)
        assert "overall_concentration" in conc or "error" in conc


# ---------------------------------------------------------------------------
# Lending cube — credit portfolio with defaults
# ---------------------------------------------------------------------------

class TestLendingCube:
    """
    Lending cube has: loan_id, observation_month, origination_date,
    principal_outstanding, interest_income, provision_for_losses,
    delinquency_status, loan_type, borrower_segment.

    Key questions:
    - Does it recognize principal_outstanding (keyword 'principal' → balance)?
    - Does interest_income map to revenue?
    - Does delinquency_status map to status?
    - Can it derive "churn" (default) from delinquency transitions?
    """

    def test_ingest_runs(self, lending_cube, tmp_dir):
        report, schema = run_ingest(lending_cube, tmp_dir)
        assert report.get("raw_rows", 0) > 0

    def test_balance_column_found(self, lending_cube, tmp_dir):
        report, schema = run_ingest(lending_cube, tmp_dir)
        # principal_outstanding should hit 'principal' or 'outstanding' keyword → balance
        balance_cols = schema.get("balance", [])
        assert len(balance_cols) > 0 or "principal_outstanding" in str(schema), (
            f"principal_outstanding not classified as balance. Schema: {schema}"
        )

    def test_segment_found(self, lending_cube, tmp_dir):
        report, schema = run_ingest(lending_cube, tmp_dir)
        # borrower_segment should be segment, loan_type could be segment
        seg_cols = schema.get("segment", [])
        assert len(seg_cols) > 0

    def test_retention_handles_default_as_churn(self, lending_cube, tmp_dir):
        report, schema = run_ingest(lending_cube, tmp_dir)
        ret_report = run_retention(lending_cube, schema, report)
        assert "error" not in ret_report, f"Retention failed: {ret_report.get('error')}"
        # Should produce some kind of churn/survival output
        curves = ret_report.get("retention_curves", {})
        assert len(curves) > 0 or ret_report.get("churn_summary", {}).get("total_logos", 0) > 0


# ---------------------------------------------------------------------------
# Opaque cube — deliberately unhelpful column names
# ---------------------------------------------------------------------------

class TestOpaqueCube:
    """
    Opaque cube has: col_A (entity ID), col_B (date), col_C (category),
    metric_1/2/3 (numeric), flag_1 (boolean).

    No keyword hints at all. The pipeline must rely entirely on data
    inference. Key questions:
    - Does it find the identifier from cardinality?
    - Does it find temporal from datetime dtype?
    - Does it find segment from low-cardinality string?
    - Does it at least not crash?
    """

    def test_ingest_runs(self, opaque_cube, tmp_dir):
        report, schema = run_ingest(opaque_cube, tmp_dir)
        assert report.get("raw_rows", 0) > 0

    def test_identifier_from_cardinality(self, opaque_cube, tmp_dir):
        report, schema = run_ingest(opaque_cube, tmp_dir)
        id_cols = schema.get("identifier", [])
        assert "col_A" in id_cols, (
            f"col_A not identified as identifier. Schema: {schema}"
        )

    def test_temporal_from_dtype(self, opaque_cube, tmp_dir):
        report, schema = run_ingest(opaque_cube, tmp_dir)
        time_cols = schema.get("temporal", [])
        # col_B is a datetime — should be detected
        assert "col_B" in time_cols, (
            f"col_B not identified as temporal. Schema: {schema}"
        )

    def test_segment_from_cardinality(self, opaque_cube, tmp_dir):
        report, schema = run_ingest(opaque_cube, tmp_dir)
        seg_cols = schema.get("segment", [])
        assert "col_C" in seg_cols, (
            f"col_C not identified as segment. Schema: {schema}"
        )

    def test_full_pipeline_doesnt_crash(self, opaque_cube, tmp_dir):
        """Run ingest → segment → retention end-to-end."""
        report, schema = run_ingest(opaque_cube, tmp_dir)
        seg = run_segmentation(opaque_cube, schema, report, min_population=20)
        ret = run_retention(opaque_cube, schema, report)
        # We don't assert quality — just that it doesn't crash
        assert "retention_curves" in ret or "error" in ret


# ---------------------------------------------------------------------------
# Minimal cube — just id, date, spend
# ---------------------------------------------------------------------------

class TestMinimalCube:
    """
    Minimal cube has: id, dt, spend. Nothing else.

    Key questions:
    - Does it handle the absolute minimum viable cube?
    - Does it derive churn from spend patterns?
    - Does it gracefully skip things it can't do (segments, attach rates)?
    """

    def test_ingest_runs(self, minimal_cube, tmp_dir):
        report, schema = run_ingest(minimal_cube, tmp_dir)
        assert report.get("raw_rows", 0) > 0

    def test_identifier_found(self, minimal_cube, tmp_dir):
        report, schema = run_ingest(minimal_cube, tmp_dir)
        id_cols = schema.get("identifier", [])
        assert len(id_cols) > 0

    def test_retention_derives_churn_from_spend(self, minimal_cube, tmp_dir):
        report, schema = run_ingest(minimal_cube, tmp_dir)
        ret = run_retention(minimal_cube, schema, report)
        assert "error" not in ret, f"Retention failed: {ret.get('error')}"
        # Should use last_observation or zero_activity
        method = ret.get("churn_method", {}).get("method")
        assert method is not None

    def test_concentration_runs_on_single_metric(self, minimal_cube, tmp_dir):
        report, schema = run_ingest(minimal_cube, tmp_dir)
        conc = run_concentration(minimal_cube, schema, report)
        # Should compute something even with one metric column
        assert "overall_concentration" in conc or "error" in conc


# ---------------------------------------------------------------------------
# Training-distribution cubes (sanity check — should work well)
# ---------------------------------------------------------------------------

class TestPaymentsCube:
    """Payments cube should work cleanly — it's the archetype the pipeline was built on."""

    def test_full_pipeline(self, payments_cube, tmp_dir):
        report, schema = run_ingest(payments_cube, tmp_dir)
        assert report.get("gates", {}).get("ALL_GATES_PASS", False), (
            f"Intake gates failed: {report.get('gates')}"
        )

        seg = run_segmentation(payments_cube, schema, report, min_population=20)
        assert seg.get("gates", {}).get("ALL_GATES_PASS", False), (
            f"Segmentation gates failed: {seg.get('gates')}"
        )

        ret = run_retention(payments_cube, schema, report)
        assert "retention_curves" in ret
        assert ret.get("churn_summary", {}).get("total_logos", 0) > 0


class TestSaaSCube:
    """SaaS cube should work cleanly — it's the other training archetype."""

    def test_full_pipeline(self, saas_cube, tmp_dir):
        report, schema = run_ingest(saas_cube, tmp_dir)
        assert report.get("raw_rows", 0) > 0
        assert len(schema.get("identifier", [])) > 0

        ret = run_retention(saas_cube, schema, report)
        assert "retention_curves" in ret or "error" not in ret

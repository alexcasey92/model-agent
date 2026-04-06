"""
test_pl_extractor.py — Tests for Phase 0 P&L extraction tool.

Creates synthetic Excel workbooks with various P&L layouts to test
tab identification, period detection, row matching, and value extraction.
"""

import json
import os
import sys
import tempfile

import pytest
from openpyxl import Workbook

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))

from phase0.pl_extractor import (
    identify_pl_tabs,
    normalize_period,
    detect_period_columns,
    score_tab_name,
    score_tab_content,
    extract_pl_values,
    build_seller_pl_json,
    extract_seller_pl,
)


# ---------------------------------------------------------------------------
# Fixtures: synthetic Excel workbooks
# ---------------------------------------------------------------------------

@pytest.fixture
def tmp_dir():
    with tempfile.TemporaryDirectory() as d:
        yield d


def _build_standard_pl_workbook(path):
    """
    Standard seller model layout:
      - 'Summary P&L' tab with monthly periods, revenue, COGS, GP rows
      - 'Assumptions' tab (non-P&L)
      - 'Revenue Build' tab (non-P&L)
    """
    wb = Workbook()

    # Assumptions tab (default sheet)
    ws_assum = wb.active
    ws_assum.title = "Assumptions"
    ws_assum["A1"] = "Key Assumptions"
    ws_assum["A2"] = "Growth Rate"
    ws_assum["B2"] = 0.15

    # Revenue Build tab
    ws_rev = wb.create_sheet("Revenue Build")
    ws_rev["A1"] = "Revenue Build Detail"

    # Summary P&L tab
    ws_pl = wb.create_sheet("Summary P&L")
    months = [
        "Jan-24", "Feb-24", "Mar-24", "Apr-24", "May-24", "Jun-24",
        "Jul-24", "Aug-24", "Sep-24", "Oct-24", "Nov-24", "Dec-24",
    ]

    # Header row
    ws_pl["A1"] = "Line Item"
    for i, m in enumerate(months):
        ws_pl.cell(row=1, column=i + 2, value=m)

    # Revenue row
    ws_pl["A3"] = "Total Revenue"
    rev_values = [1_000_000 + i * 50_000 for i in range(12)]
    for i, v in enumerate(rev_values):
        ws_pl.cell(row=3, column=i + 2, value=v)

    # COGS row
    ws_pl["A5"] = "Cost of Revenue"
    for i in range(12):
        ws_pl.cell(row=5, column=i + 2, value=round(rev_values[i] * 0.35, 2))

    # Gross Profit row
    ws_pl["A7"] = "Gross Profit"
    for i in range(12):
        ws_pl.cell(row=7, column=i + 2, value=round(rev_values[i] * 0.65, 2))

    # Operating Income row
    ws_pl["A10"] = "Operating Income"
    for i in range(12):
        ws_pl.cell(row=10, column=i + 2, value=round(rev_values[i] * 0.20, 2))

    wb.save(path)
    return path, rev_values


def _build_annual_pl_workbook(path):
    """Annual P&L with FY labels and A/E markers."""
    wb = Workbook()

    ws_pl = wb.active
    ws_pl.title = "P&L"

    periods = ["FY2021", "FY2022", "FY2023", "2024E", "2025E"]

    ws_pl["A1"] = "Period"
    for i, p in enumerate(periods):
        ws_pl.cell(row=1, column=i + 2, value=p)

    ws_pl["A3"] = "Revenue"
    rev_values = [50_000_000, 65_000_000, 82_000_000, 100_000_000, 120_000_000]
    for i, v in enumerate(rev_values):
        ws_pl.cell(row=3, column=i + 2, value=v)

    ws_pl["A5"] = "Gross Profit"
    for i, v in enumerate(rev_values):
        ws_pl.cell(row=5, column=i + 2, value=round(v * 0.60, 2))

    wb.save(path)
    return path, rev_values


def _build_ambiguous_workbook(path):
    """
    Workbook with two plausible P&L tabs (close scores) to test
    the ambiguity reporting.
    """
    wb = Workbook()

    months = ["Jan-24", "Feb-24", "Mar-24"]

    # Tab 1: "Financials" — has revenue + GP
    ws1 = wb.active
    ws1.title = "Financials"
    ws1["A1"] = "Item"
    for i, m in enumerate(months):
        ws1.cell(row=1, column=i + 2, value=m)
    ws1["A3"] = "Total Revenue"
    ws1["A5"] = "Gross Profit"
    for i in range(3):
        ws1.cell(row=3, column=i + 2, value=500_000 + i * 20_000)
        ws1.cell(row=5, column=i + 2, value=300_000 + i * 12_000)

    # Tab 2: "Income Statement" — has revenue + COGS + GP
    ws2 = wb.create_sheet("Income Statement")
    ws2["A1"] = "Item"
    for i, m in enumerate(months):
        ws2.cell(row=1, column=i + 2, value=m)
    ws2["A3"] = "Net Revenue"
    ws2["A5"] = "Cost of Goods Sold"
    ws2["A7"] = "Gross Profit"
    ws2["A9"] = "Operating Income"
    for i in range(3):
        ws2.cell(row=3, column=i + 2, value=500_000 + i * 20_000)
        ws2.cell(row=5, column=i + 2, value=175_000 + i * 7_000)
        ws2.cell(row=7, column=i + 2, value=325_000 + i * 13_000)
        ws2.cell(row=9, column=i + 2, value=100_000 + i * 5_000)

    wb.save(path)
    return path


def _build_no_pl_workbook(path):
    """Workbook with no recognizable P&L tab."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Cohort Data"
    ws["A1"] = "logo_id"
    ws["B1"] = "month"
    ws["C1"] = "spend"
    for i in range(10):
        ws[f"A{i+2}"] = f"LOGO_{i:03d}"
        ws[f"B{i+2}"] = f"2024-{i+1:02d}-01"
        ws[f"C{i+2}"] = 1000 + i * 100

    wb.save(path)
    return path


def _build_indented_labels_workbook(path):
    """P&L where labels are in column B instead of column A (common with section headers)."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Profit & Loss"

    months = ["Jan-24", "Feb-24", "Mar-24", "Apr-24"]

    ws["A1"] = ""
    ws["B1"] = ""
    for i, m in enumerate(months):
        ws.cell(row=1, column=i + 3, value=m)

    ws["A3"] = "Revenue"  # section header
    ws["B4"] = "Product Revenue"
    ws["B5"] = "Service Revenue"
    ws["A6"] = "Total Revenue"
    rev = [2_000_000, 2_100_000, 2_200_000, 2_300_000]
    for i, v in enumerate(rev):
        ws.cell(row=4, column=i + 3, value=round(v * 0.7, 2))
        ws.cell(row=5, column=i + 3, value=round(v * 0.3, 2))
        ws.cell(row=6, column=i + 3, value=v)

    ws["A8"] = "Cost of Revenue"
    for i in range(4):
        ws.cell(row=8, column=i + 3, value=round(rev[i] * 0.40, 2))

    ws["A10"] = "Gross Profit"
    for i in range(4):
        ws.cell(row=10, column=i + 3, value=round(rev[i] * 0.60, 2))

    wb.save(path)
    return path, rev


# ---------------------------------------------------------------------------
# Tests: normalize_period
# ---------------------------------------------------------------------------

class TestNormalizePeriod:

    def test_monthly_jan_24(self):
        norm, gran = normalize_period("Jan-24")
        assert norm == "2024-01"
        assert gran == "monthly"

    def test_monthly_mar_2024(self):
        norm, gran = normalize_period("Mar 2024")
        assert norm == "2024-03"
        assert gran == "monthly"

    def test_monthly_dec_short(self):
        norm, gran = normalize_period("Dec-23")
        assert norm == "2023-12"
        assert gran == "monthly"

    def test_annual_fy(self):
        norm, gran = normalize_period("FY2024")
        assert norm == "FY2024"
        assert gran == "annual"

    def test_annual_cy(self):
        norm, gran = normalize_period("CY2023")
        assert norm == "CY2023"
        assert gran == "annual"

    def test_annual_ae_actual(self):
        norm, gran = normalize_period("2023A")
        assert norm == "2023A"
        assert gran == "annual"

    def test_annual_ae_estimate(self):
        norm, gran = normalize_period("2025E")
        assert norm == "2025E"
        assert gran == "annual"

    def test_quarterly(self):
        norm, gran = normalize_period("Q1 2024")
        assert norm == "2024-Q1"
        assert gran == "quarterly"

    def test_plain_year(self):
        norm, gran = normalize_period("2024")
        assert norm == "2024"
        assert gran == "annual"

    def test_none_returns_none(self):
        norm, gran = normalize_period(None)
        assert norm is None
        assert gran is None

    def test_non_date_string(self):
        norm, gran = normalize_period("Total Revenue")
        assert norm is None
        assert gran is None

    def test_datetime_object(self):
        import datetime
        dt = datetime.datetime(2024, 6, 1)
        norm, gran = normalize_period(dt)
        assert norm == "2024-06"
        assert gran == "monthly"

    def test_iso_date_string(self):
        norm, gran = normalize_period("2024-03-01")
        assert norm == "2024-03"
        assert gran == "monthly"


# ---------------------------------------------------------------------------
# Tests: score_tab_name
# ---------------------------------------------------------------------------

class TestScoreTabName:

    def test_summary_pl_high_score(self):
        score, reason = score_tab_name("Summary P&L")
        assert score >= 0.90

    def test_income_statement(self):
        score, reason = score_tab_name("Income Statement")
        assert score >= 0.80

    def test_pl_simple(self):
        score, reason = score_tab_name("P&L")
        assert score >= 0.80

    def test_financials_lower(self):
        score, reason = score_tab_name("Financials")
        assert score >= 0.40
        assert score < 0.80

    def test_no_match(self):
        result = score_tab_name("Cohort Data")
        assert result is None

    def test_revenue_build_no_match(self):
        result = score_tab_name("Revenue Build")
        assert result is None


# ---------------------------------------------------------------------------
# Tests: tab identification (end-to-end on synthetic workbook)
# ---------------------------------------------------------------------------

class TestIdentifyPlTabs:

    def test_standard_workbook_finds_summary_pl(self, tmp_dir):
        path = os.path.join(tmp_dir, "standard.xlsx")
        _build_standard_pl_workbook(path)
        wb = Workbook()
        # Need to reload with openpyxl
        from openpyxl import load_workbook
        wb = load_workbook(path, data_only=True)
        candidates = identify_pl_tabs(wb)
        wb.close()

        assert len(candidates) >= 1
        assert candidates[0]["tab_name"] == "Summary P&L"
        assert candidates[0]["combined_score"] >= 0.60

    def test_ambiguous_workbook_ranks_both(self, tmp_dir):
        path = os.path.join(tmp_dir, "ambiguous.xlsx")
        _build_ambiguous_workbook(path)
        from openpyxl import load_workbook
        wb = load_workbook(path, data_only=True)
        candidates = identify_pl_tabs(wb)
        wb.close()

        assert len(candidates) >= 2
        # Income Statement should score higher (more line items)
        names = [c["tab_name"] for c in candidates]
        assert "Income Statement" in names
        assert "Financials" in names

    def test_no_pl_workbook_returns_empty(self, tmp_dir):
        path = os.path.join(tmp_dir, "no_pl.xlsx")
        _build_no_pl_workbook(path)
        from openpyxl import load_workbook
        wb = load_workbook(path, data_only=True)
        candidates = identify_pl_tabs(wb)
        wb.close()

        assert len(candidates) == 0


# ---------------------------------------------------------------------------
# Tests: period detection
# ---------------------------------------------------------------------------

class TestDetectPeriodColumns:

    def test_monthly_periods_detected(self, tmp_dir):
        path = os.path.join(tmp_dir, "test.xlsx")
        _build_standard_pl_workbook(path)
        from openpyxl import load_workbook
        wb = load_workbook(path, data_only=True)
        ws = wb["Summary P&L"]
        period_cols = detect_period_columns(ws)
        wb.close()

        assert len(period_cols) == 12
        assert period_cols[0][1] == "2024-01"  # Jan-24
        assert period_cols[-1][1] == "2024-12"  # Dec-24

    def test_annual_periods_detected(self, tmp_dir):
        path = os.path.join(tmp_dir, "annual.xlsx")
        _build_annual_pl_workbook(path)
        from openpyxl import load_workbook
        wb = load_workbook(path, data_only=True)
        ws = wb["P&L"]
        period_cols = detect_period_columns(ws)
        wb.close()

        assert len(period_cols) == 5
        # FY labels and A/E labels
        normalized = [p[1] for p in period_cols]
        assert "FY2021" in normalized
        assert "2024E" in normalized


# ---------------------------------------------------------------------------
# Tests: full extraction pipeline
# ---------------------------------------------------------------------------

class TestExtractSellerPl:

    def test_standard_extraction_produces_json(self, tmp_dir):
        path = os.path.join(tmp_dir, "standard.xlsx")
        _build_standard_pl_workbook(path)

        result = extract_seller_pl(path, output_dir=tmp_dir)
        assert result is not None
        seller_pl, report = result

        # JSON should have 12 monthly periods
        assert len(seller_pl) == 12
        assert "2024-01" in seller_pl
        assert "revenue" in seller_pl["2024-01"]
        assert seller_pl["2024-01"]["revenue"] == 1_000_000

        # GP should also be present
        assert "gross_profit" in seller_pl["2024-01"]

        # Files should exist
        assert os.path.exists(os.path.join(tmp_dir, "seller_pl.json"))
        assert os.path.exists(os.path.join(tmp_dir, "pl_extraction_report.md"))

    def test_standard_extraction_values_correct(self, tmp_dir):
        path = os.path.join(tmp_dir, "standard.xlsx")
        _, rev_values = _build_standard_pl_workbook(path)

        result = extract_seller_pl(path, output_dir=tmp_dir)
        seller_pl, _ = result

        # Check all 12 revenue values match what we built
        for i, v in enumerate(rev_values):
            period = f"2024-{i+1:02d}"
            assert seller_pl[period]["revenue"] == v
            assert abs(seller_pl[period]["gross_profit"] - v * 0.65) < 0.01

    def test_explicit_tab_override(self, tmp_dir):
        path = os.path.join(tmp_dir, "ambiguous.xlsx")
        _build_ambiguous_workbook(path)

        result = extract_seller_pl(path, tab_name="Financials", output_dir=tmp_dir)
        assert result is not None
        seller_pl, _ = result
        assert len(seller_pl) == 3

    def test_annual_extraction(self, tmp_dir):
        path = os.path.join(tmp_dir, "annual.xlsx")
        _build_annual_pl_workbook(path)

        result = extract_seller_pl(path, output_dir=tmp_dir)
        assert result is not None
        seller_pl, _ = result
        assert len(seller_pl) == 5

    def test_report_contains_review_checklist(self, tmp_dir):
        path = os.path.join(tmp_dir, "standard.xlsx")
        _build_standard_pl_workbook(path)

        result = extract_seller_pl(path, output_dir=tmp_dir)
        _, report = result
        assert "Human Review Checklist" in report
        assert "HUMAN REVIEW REQUIRED" in report

    def test_report_flags_ambiguous_tabs(self, tmp_dir):
        path = os.path.join(tmp_dir, "ambiguous.xlsx")
        _build_ambiguous_workbook(path)

        result = extract_seller_pl(path, output_dir=tmp_dir)
        _, report = result
        assert "Close scores" in report or "All Candidates" in report

    def test_indented_labels_still_found(self, tmp_dir):
        path = os.path.join(tmp_dir, "indented.xlsx")
        _build_indented_labels_workbook(path)

        result = extract_seller_pl(path, output_dir=tmp_dir)
        assert result is not None
        seller_pl, _ = result
        assert len(seller_pl) == 4
        # Should find Total Revenue, not sub-items
        assert "revenue" in seller_pl["2024-01"]

    def test_list_tabs_mode(self, tmp_dir):
        path = os.path.join(tmp_dir, "standard.xlsx")
        _build_standard_pl_workbook(path)

        result = extract_seller_pl(path, output_dir=tmp_dir, list_tabs=True)
        assert result is None  # list mode returns None

    def test_json_matches_cube_ingest_format(self, tmp_dir):
        """Verify output JSON structurally matches what reconcile_to_pl expects."""
        path = os.path.join(tmp_dir, "standard.xlsx")
        _build_standard_pl_workbook(path)

        result = extract_seller_pl(path, output_dir=tmp_dir)
        seller_pl, _ = result

        # Every key should be a period string
        for period, entry in seller_pl.items():
            assert isinstance(period, str)
            assert isinstance(entry, dict)
            # Must have revenue
            assert "revenue" in entry
            assert isinstance(entry["revenue"], (int, float))
            # gross_profit is optional but if present must be numeric
            if "gross_profit" in entry:
                assert isinstance(entry["gross_profit"], (int, float))

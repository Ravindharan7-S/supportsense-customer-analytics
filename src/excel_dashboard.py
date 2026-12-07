"""
Module 6 & 8: Interactive Excel Dashboard Generator for SupportSense.

Builds a multi-sheet executive workbook (`reports/excel/SupportSense_Executive_Dashboard.xlsx`)
using OpenPyXL with:
- Sheet 1 (`Executive_Dashboard`): Formula-driven KPI cards + 6 native Excel charts
- Sheet 2 (`Analytics_Tables`): Live Excel formulas (`COUNTIF`, `COUNTIFS`, `AVERAGEIFS`,
  `IFERROR`) across Category, Priority, Monthly Trend, Channel, Status, Product, City,
  and Top Issue Types
- Sheet 3 (`Agent_Performance`): Formula-driven 25-agent scorecard with conditional formatting
- Sheet 4 (`Tickets_Data`): Structured Excel Table (`tbl_Tickets`) with AutoFilter dropdowns
  and SLA breach highlighting
"""

from pathlib import Path
import platform
import subprocess
from typing import Any, Dict, List

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, DoughnutChart, LineChart, Reference
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

from src.config import CLEANED_CSV_PATH, DASHBOARD_XLSX_PATH, ensure_directories

# Explicit deterministic column order for `Tickets_Data` (A through X)
TICKET_EXPORT_COLUMNS = [
    "ticket_id",              # A
    "created_at",             # B
    "resolved_at",            # C
    "customer_type",          # D
    "channel",                # E
    "category",               # F
    "issue_type",             # G
    "priority",               # H
    "assigned_team",          # I
    "agent_id",               # J
    "city",                   # K
    "product",                # L
    "first_response_minutes", # M
    "resolution_hours",       # N
    "status",                 # O
    "satisfaction_rating",    # P
    "reopened",               # Q
    "sla_target_hours",       # R
    "sla_breached",           # S
    "created_month",          # T
    "created_month_label",    # U
    "first_response_bucket",  # V
    "resolution_bucket",      # W
    "csat_sentiment",         # X
]

# Styling constants
NAVY_FILL = PatternFill("solid", fgColor="1B365D")
TEAL_FILL = PatternFill("solid", fgColor="0F766E")
SUBHEADER_FILL = PatternFill("solid", fgColor="E2E8F0")
CARD_BG_FILL = PatternFill("solid", fgColor="F8FAFC")
CARD_ACCENT_FILL = PatternFill("solid", fgColor="EFF6FF")
ALERT_RED_FILL = PatternFill("solid", fgColor="FEE2E2")
PASS_GREEN_FILL = PatternFill("solid", fgColor="DCFCE7")

TITLE_FONT = Font(name="Calibri", size=18, bold=True, color="FFFFFF")
SUBTITLE_FONT = Font(name="Calibri", size=10, italic=True, color="E2E8F0")
SECTION_FONT = Font(name="Calibri", size=12, bold=True, color="1B365D")
HEADER_FONT = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
CARD_LABEL_FONT = Font(name="Calibri", size=9, bold=True, color="475569")
CARD_VALUE_FONT = Font(name="Calibri", size=18, bold=True, color="1B365D")
BODY_FONT = Font(name="Calibri", size=10, color="1E293B")
BOLD_BODY_FONT = Font(name="Calibri", size=10, bold=True, color="1E293B")

THIN_GRAY = Side(border_style="thin", color="CBD5E1")
MED_NAVY = Side(border_style="medium", color="1B365D")
CELL_BORDER = Border(left=THIN_GRAY, right=THIN_GRAY, top=THIN_GRAY, bottom=THIN_GRAY)
CARD_BORDER = Border(left=MED_NAVY, right=THIN_GRAY, top=THIN_GRAY, bottom=THIN_GRAY)


def _style_table_header(ws: Any, row_idx: int, start_col: int, headers: List[str]) -> None:
    """Apply consistent navy header styling to a summary table header row."""
    for offset, text in enumerate(headers):
        cell = ws.cell(row=row_idx, column=start_col + offset, value=text)
        cell.font = HEADER_FONT
        cell.fill = NAVY_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = CELL_BORDER
    ws.row_dimensions[row_idx].height = 24


def _build_tickets_sheet(wb: Workbook, df: pd.DataFrame) -> int:
    """Populate `Tickets_Data` as an Excel Table with AutoFilter and formatting."""
    ws = wb.create_sheet(title="Tickets_Data")
    ws.views.sheetView[0].showGridLines = True

    export_df = df[TICKET_EXPORT_COLUMNS].copy()
    export_df["created_at"] = pd.to_datetime(export_df["created_at"])
    export_df["resolved_at"] = pd.to_datetime(export_df["resolved_at"])

    # Write header
    for col_idx, col_name in enumerate(TICKET_EXPORT_COLUMNS, start=1):
        cell = ws.cell(row=1, column=col_idx, value=col_name)
        cell.font = HEADER_FONT
        cell.fill = NAVY_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 24

    # Write rows converting NaN/NaT cleanly to None for accurate Excel formulas
    for row_idx, record in enumerate(export_df.itertuples(index=False, name=None), start=2):
        for col_idx, val in enumerate(record, start=1):
            clean_val = None if pd.isna(val) else val
            if hasattr(clean_val, "to_pydatetime"):
                clean_val = clean_val.to_pydatetime()
            cell = ws.cell(row=row_idx, column=col_idx, value=clean_val)
            cell.font = BODY_FONT
            if col_idx in (2, 3) and clean_val is not None:
                cell.number_format = "yyyy-mm-dd hh:mm"
            elif col_idx == 14 and clean_val is not None:
                cell.number_format = "0.0"

    last_row = len(export_df) + 1
    last_col_letter = get_column_letter(len(TICKET_EXPORT_COLUMNS))

    # Add true Excel Table with built-in AutoFilter dropdowns
    table = Table(displayName="tbl_Tickets", ref=f"A1:{last_col_letter}{last_row}")
    table.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2",
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False,
    )
    ws.add_table(table)
    ws.freeze_panes = "B2"

    # Highlight SLA breaches in red and SLA met in green
    sla_col_range = f"S2:S{last_row}"
    ws.conditional_formatting.add(
        sla_col_range,
        CellIsRule(operator="equal", formula=['"Yes"'], fill=ALERT_RED_FILL),
    )
    ws.conditional_formatting.add(
        sla_col_range,
        CellIsRule(operator="equal", formula=['"No"'], fill=PASS_GREEN_FILL),
    )

    # Set readable column widths
    widths = {
        1: 12, 2: 18, 3: 18, 4: 14, 5: 12, 6: 13, 7: 25, 8: 11,
        9: 19, 10: 11, 11: 14, 12: 21, 13: 16, 14: 15, 15: 17, 16: 14,
        17: 11, 18: 14, 19: 15, 20: 14, 21: 15, 22: 16, 23: 15, 24: 18,
    }
    for col_idx, width in widths.items():
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    return last_row


def _write_dimension_formula_table(
    ws: Any,
    start_row: int,
    title: str,
    dim_header: str,
    dim_values: List[Any],
    ticket_col_letter: str,
    last_ticket_row: int,
    include_sla_target: bool = False,
) -> Dict[str, int]:
    """
    Create a formula-driven summary table referencing `Tickets_Data`.

    Returns row bounds (`header_row`, `first_data_row`, `last_data_row`).
    """
    ws.cell(row=start_row, column=1, value=title).font = SECTION_FONT
    header_row = start_row + 1

    headers = [
        dim_header,
        "Total Tickets",
        "Resolved Tickets",
        "Open / Pending",
        "Avg First Resp (min)",
        "Avg Resolution (hrs)",
        "Avg CSAT",
        "SLA Breaches",
        "SLA Compliance %",
    ]
    _style_table_header(ws, header_row, 1, headers)

    rng_dim = f"Tickets_Data!${ticket_col_letter}$2:${ticket_col_letter}${last_ticket_row}"
    rng_status = f"Tickets_Data!$O$2:$O${last_ticket_row}"
    rng_fr = f"Tickets_Data!$M$2:$M${last_ticket_row}"
    rng_res = f"Tickets_Data!$N$2:$N${last_ticket_row}"
    rng_csat = f"Tickets_Data!$P$2:$P${last_ticket_row}"
    rng_sla = f"Tickets_Data!$S$2:$S${last_ticket_row}"

    first_data = header_row + 1
    for idx, val in enumerate(dim_values):
        r = first_data + idx
        crit = f"$A{r}"
        ws.cell(row=r, column=1, value=val).font = BOLD_BODY_FONT
        ws.cell(row=r, column=2, value=f'=COUNTIF({rng_dim},{crit})').number_format = "#,##0"
        ws.cell(row=r, column=3, value=f'=COUNTIFS({rng_dim},{crit},{rng_status},"Resolved")').number_format = "#,##0"
        ws.cell(row=r, column=4, value=f"=B{r}-C{r}").number_format = "#,##0"
        ws.cell(row=r, column=5, value=f'=IFERROR(AVERAGEIF({rng_dim},{crit},{rng_fr}),0)').number_format = "0.0"
        ws.cell(row=r, column=6, value=f'=IFERROR(AVERAGEIFS({rng_res},{rng_dim},{crit},{rng_status},"Resolved"),0)').number_format = "0.0"
        ws.cell(row=r, column=7, value=f'=IFERROR(AVERAGEIFS({rng_csat},{rng_dim},{crit},{rng_status},"Resolved"),0)').number_format = "0.00"
        ws.cell(row=r, column=8, value=f'=COUNTIFS({rng_dim},{crit},{rng_sla},"Yes")').number_format = "#,##0"
        ws.cell(row=r, column=9, value=f'=IFERROR(COUNTIFS({rng_dim},{crit},{rng_sla},"No")/C{r},0)').number_format = "0.0%"

        for c in range(1, 10):
            cell = ws.cell(row=r, column=c)
            if c > 1:
                cell.font = BODY_FONT
                cell.alignment = Alignment(horizontal="right", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")
            cell.border = CELL_BORDER

    last_data = first_data + len(dim_values) - 1
    total_row = last_data + 1
    ws.cell(row=total_row, column=1, value="Total / Overall").font = BOLD_BODY_FONT
    ws.cell(row=total_row, column=2, value=f"=SUM(B{first_data}:B{last_data})").number_format = "#,##0"
    ws.cell(row=total_row, column=3, value=f"=SUM(C{first_data}:C{last_data})").number_format = "#,##0"
    ws.cell(row=total_row, column=4, value=f"=SUM(D{first_data}:D{last_data})").number_format = "#,##0"
    ws.cell(row=total_row, column=5, value=f"=AVERAGE({rng_fr})").number_format = "0.0"
    ws.cell(row=total_row, column=6, value=f'=AVERAGEIF({rng_status},"Resolved",{rng_res})').number_format = "0.0"
    ws.cell(row=total_row, column=7, value=f"=AVERAGE({rng_csat})").number_format = "0.00"
    ws.cell(row=total_row, column=8, value=f"=SUM(H{first_data}:H{last_data})").number_format = "#,##0"
    ws.cell(row=total_row, column=9, value=f'=IFERROR(COUNTIF({rng_sla},"No")/C{total_row},0)').number_format = "0.0%"
    for c in range(1, 10):
        cell = ws.cell(row=total_row, column=c)
        cell.font = BOLD_BODY_FONT
        cell.fill = SUBHEADER_FILL
        cell.border = CELL_BORDER
        if c > 1:
            cell.alignment = Alignment(horizontal="right", vertical="center")

    # Apply color scale to SLA Compliance % column
    ws.conditional_formatting.add(
        f"I{first_data}:I{last_data}",
        ColorScaleRule(
            start_type="min", start_color="FCA5A5",
            mid_type="percentile", mid_value=50, mid_color="FDE68A",
            end_type="max", end_color="86EFAC",
        ),
    )

    return {
        "header_row": header_row,
        "first_data_row": first_data,
        "last_data_row": last_data,
        "total_row": total_row,
    }


def _build_analytics_tables_sheet(
    wb: Workbook, df: pd.DataFrame, last_ticket_row: int
) -> Dict[str, Dict[str, int]]:
    """Build `Analytics_Tables` with formula-driven summary sections."""
    ws = wb.create_sheet(title="Analytics_Tables")
    ws.views.sheetView[0].showGridLines = True

    ws["A1"] = "SupportSense – Dynamic Formula Summary Model"
    ws["A1"].font = Font(name="Calibri", size=15, bold=True, color="1B365D")
    ws["A2"] = "All metrics below compute dynamically via Excel formulas linked to `Tickets_Data`."
    ws["A2"].font = Font(name="Calibri", size=10, italic=True, color="475569")

    bounds: Dict[str, Dict[str, int]] = {}
    cursor_row = 4

    # 1. Category breakdown (Col F in Tickets_Data)
    categories = sorted(df["category"].unique().tolist())
    bounds["category"] = _write_dimension_formula_table(
        ws, cursor_row, "1. Complaint Category Performance", "Category",
        categories, "F", last_ticket_row
    )
    cursor_row = bounds["category"]["total_row"] + 3

    # 2. Priority breakdown (Col H in Tickets_Data)
    priorities = ["Critical", "High", "Medium", "Low"]
    bounds["priority"] = _write_dimension_formula_table(
        ws, cursor_row, "2. Priority & SLA Performance", "Priority",
        priorities, "H", last_ticket_row
    )
    cursor_row = bounds["priority"]["total_row"] + 3

    # 3. Monthly trend (Col T in Tickets_Data = YYYY-MM)
    months = sorted(df["created_month"].unique().tolist())
    bounds["monthly"] = _write_dimension_formula_table(
        ws, cursor_row, "3. Monthly Ticket & SLA Trend", "Month (YYYY-MM)",
        months, "T", last_ticket_row
    )
    cursor_row = bounds["monthly"]["total_row"] + 3

    # 4. Channel breakdown (Col E)
    channels = sorted(df["channel"].unique().tolist())
    bounds["channel"] = _write_dimension_formula_table(
        ws, cursor_row, "4. Support Channel Performance", "Channel",
        channels, "E", last_ticket_row
    )
    cursor_row = bounds["channel"]["total_row"] + 3

    # 5. Status breakdown (Col O)
    statuses = ["Resolved", "In Progress", "Open", "Pending Customer"]
    bounds["status"] = _write_dimension_formula_table(
        ws, cursor_row, "5. Ticket Status Distribution", "Status",
        statuses, "O", last_ticket_row
    )
    cursor_row = bounds["status"]["total_row"] + 3

    # 6. Product breakdown (Col L)
    products = sorted(df["product"].unique().tolist())
    bounds["product"] = _write_dimension_formula_table(
        ws, cursor_row, "6. Product Complaint Breakdown", "Product",
        products, "L", last_ticket_row
    )
    cursor_row = bounds["product"]["total_row"] + 3

    # 7. City breakdown (Col K)
    cities = sorted(df["city"].unique().tolist())
    bounds["city"] = _write_dimension_formula_table(
        ws, cursor_row, "7. City Support Load & SLA", "City",
        cities, "K", last_ticket_row
    )
    cursor_row = bounds["city"]["total_row"] + 3

    # 8. Top 10 Issue Types (Col G)
    top_issues = df["issue_type"].value_counts().head(10).index.tolist()
    bounds["issue_type"] = _write_dimension_formula_table(
        ws, cursor_row, "8. Top 10 Specific Issue Types", "Issue Type",
        top_issues, "G", last_ticket_row
    )

    widths = {1: 26, 2: 14, 3: 16, 4: 15, 5: 20, 6: 20, 7: 12, 8: 14, 9: 18}
    for c, w in widths.items():
        ws.column_dimensions[get_column_letter(c)].width = w

    return bounds


def _build_agent_sheet(
    wb: Workbook, df: pd.DataFrame, last_ticket_row: int
) -> Dict[str, int]:
    """Build `Agent_Performance` scorecard using live Excel formulas."""
    ws = wb.create_sheet(title="Agent_Performance")
    ws.views.sheetView[0].showGridLines = True

    ws["A1"] = "SupportSense – Agent Performance Scorecard"
    ws["A1"].font = Font(name="Calibri", size=15, bold=True, color="1B365D")
    ws["A2"] = "Sorted by SLA Compliance % (descending); metrics update automatically from `Tickets_Data`."
    ws["A2"].font = Font(name="Calibri", size=10, italic=True, color="475569")

    # Sort agents by SLA compliance % in Python for clean initial ranking
    resolved = df[df["is_resolved"] == 1]
    agent_order = (
        resolved.assign(sla_met=(resolved["sla_breached"] == "No").astype(int))
        .groupby("agent_id")["sla_met"]
        .mean()
        .sort_values(ascending=False)
        .index.tolist()
    )

    header_row = 4
    headers = [
        "Agent ID",
        "Total Tickets",
        "Resolved Tickets",
        "Avg First Resp (min)",
        "Avg Resolution (hrs)",
        "Avg CSAT",
        "SLA Met",
        "SLA Breached",
        "SLA Compliance %",
        "Reopened Tickets",
    ]
    _style_table_header(ws, header_row, 1, headers)

    rng_agent = f"Tickets_Data!$J$2:$J${last_ticket_row}"
    rng_status = f"Tickets_Data!$O$2:$O${last_ticket_row}"
    rng_fr = f"Tickets_Data!$M$2:$M${last_ticket_row}"
    rng_res = f"Tickets_Data!$N$2:$N${last_ticket_row}"
    rng_csat = f"Tickets_Data!$P$2:$P${last_ticket_row}"
    rng_sla = f"Tickets_Data!$S$2:$S${last_ticket_row}"
    rng_reopen = f"Tickets_Data!$Q$2:$Q${last_ticket_row}"

    first_data = 5
    for idx, agent_id in enumerate(agent_order):
        r = first_data + idx
        crit = f"$A{r}"
        ws.cell(row=r, column=1, value=agent_id).font = BOLD_BODY_FONT
        ws.cell(row=r, column=2, value=f'=COUNTIF({rng_agent},{crit})').number_format = "#,##0"
        ws.cell(row=r, column=3, value=f'=COUNTIFS({rng_agent},{crit},{rng_status},"Resolved")').number_format = "#,##0"
        ws.cell(row=r, column=4, value=f'=IFERROR(AVERAGEIF({rng_agent},{crit},{rng_fr}),0)').number_format = "0.0"
        ws.cell(row=r, column=5, value=f'=IFERROR(AVERAGEIFS({rng_res},{rng_agent},{crit},{rng_status},"Resolved"),0)').number_format = "0.0"
        ws.cell(row=r, column=6, value=f'=IFERROR(AVERAGEIFS({rng_csat},{rng_agent},{crit},{rng_status},"Resolved"),0)').number_format = "0.00"
        ws.cell(row=r, column=7, value=f'=COUNTIFS({rng_agent},{crit},{rng_sla},"No")').number_format = "#,##0"
        ws.cell(row=r, column=8, value=f'=COUNTIFS({rng_agent},{crit},{rng_sla},"Yes")').number_format = "#,##0"
        ws.cell(row=r, column=9, value=f"=IFERROR(G{r}/C{r},0)").number_format = "0.0%"
        ws.cell(row=r, column=10, value=f'=COUNTIFS({rng_agent},{crit},{rng_reopen},"Yes")').number_format = "#,##0"

        for c in range(1, 11):
            cell = ws.cell(row=r, column=c)
            if c > 1:
                cell.font = BODY_FONT
                cell.alignment = Alignment(horizontal="right", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = CELL_BORDER

    last_data = first_data + len(agent_order) - 1
    ws.auto_filter.ref = f"A{header_row}:J{last_data}"
    ws.freeze_panes = "A5"

    ws.conditional_formatting.add(
        f"I{first_data}:I{last_data}",
        ColorScaleRule(
            start_type="min", start_color="FCA5A5",
            mid_type="percentile", mid_value=50, mid_color="FDE68A",
            end_type="max", end_color="86EFAC",
        ),
    )

    widths = {1: 12, 2: 14, 3: 16, 4: 20, 5: 20, 6: 12, 7: 11, 8: 14, 9: 18, 10: 17}
    for c, w in widths.items():
        ws.column_dimensions[get_column_letter(c)].width = w

    return {"header_row": header_row, "first_data_row": first_data, "last_data_row": last_data}


def _add_kpi_card(
    ws: Any,
    start_col: int,
    start_row: int,
    label: str,
    formula: str,
    number_format: str,
    accent: bool = False,
) -> None:
    """Render a styled 2-column × 3-row KPI card with a live Excel formula."""
    end_col = start_col + 1
    ws.merge_cells(
        start_row=start_row, start_column=start_col, end_row=start_row, end_column=end_col
    )
    ws.merge_cells(
        start_row=start_row + 1, start_column=start_col, end_row=start_row + 2, end_column=end_col
    )

    fill = CARD_ACCENT_FILL if accent else CARD_BG_FILL
    lbl_cell = ws.cell(row=start_row, column=start_col, value=label)
    lbl_cell.font = CARD_LABEL_FONT
    lbl_cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)

    val_cell = ws.cell(row=start_row + 1, column=start_col, value=formula)
    val_cell.font = CARD_VALUE_FONT
    val_cell.number_format = number_format
    val_cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)

    for r in range(start_row, start_row + 3):
        for c in range(start_col, end_col + 1):
            cell = ws.cell(row=r, column=c)
            cell.fill = fill
            cell.border = Border(
                left=MED_NAVY if c == start_col else None,
                right=THIN_GRAY if c == end_col else None,
                top=THIN_GRAY if r == start_row else None,
                bottom=THIN_GRAY if r == start_row + 2 else None,
            )


def _build_executive_dashboard(
    wb: Workbook,
    last_ticket_row: int,
    bounds: Dict[str, Dict[str, int]],
    agent_bounds: Dict[str, int],
) -> None:
    """Build the front-page `Executive_Dashboard` sheet with KPI cards and 6 charts."""
    ws = wb.create_sheet(title="Executive_Dashboard", index=0)
    ws.views.sheetView[0].showGridLines = False

    # Banner (Columns A-N = 14 cols, matching 5 KPI cards with 1-col spacers)
    ws.merge_cells("A1:N1")
    ws["A1"] = "SupportSense – Customer Complaint Intelligence Dashboard"
    ws["A1"].font = TITLE_FONT
    ws["A1"].fill = NAVY_FILL
    ws["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 34

    ws.merge_cells("A2:N2")
    ws["A2"] = (
        '="Live Executive Summary | Tickets Analyzed: " & COUNTA(Tickets_Data!A2:A'
        + str(last_ticket_row)
        + ') & " | Period: " & TEXT(MIN(Tickets_Data!B2:B'
        + str(last_ticket_row)
        + '),"mmm yyyy") & " – " & TEXT(MAX(Tickets_Data!B2:B'
        + str(last_ticket_row)
        + '),"mmm yyyy")'
    )
    ws["A2"].font = SUBTITLE_FONT
    ws["A2"].fill = TEAL_FILL
    ws["A2"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[2].height = 22

    # 8 KPI Cards across two rows (Columns A-P, 2 cols per card, 4 cards per row)
    rng_id = f"Tickets_Data!A2:A{last_ticket_row}"
    rng_status = f"Tickets_Data!O2:O{last_ticket_row}"
    rng_res_hrs = f"Tickets_Data!N2:N{last_ticket_row}"
    rng_csat = f"Tickets_Data!P2:P{last_ticket_row}"
    rng_sla = f"Tickets_Data!S2:S{last_ticket_row}"
    rng_reopen = f"Tickets_Data!Q2:Q{last_ticket_row}"
    rng_fr = f"Tickets_Data!M2:M{last_ticket_row}"

    cards_row1 = [
        (1, "TOTAL TICKETS", f"=COUNTA({rng_id})", "#,##0", True),
        (4, "RESOLVED TICKETS", f'=COUNTIF({rng_status},"Resolved")', "#,##0", False),
        (7, "OPEN / UNRESOLVED", f'=COUNTIF({rng_status},"<>Resolved")', "#,##0", False),
        (10, "SLA COMPLIANCE %", f'=IFERROR(COUNTIF({rng_sla},"No")/COUNTIF({rng_status},"Resolved"),0)', "0.0%", True),
        (13, "AVG CSAT RATING (1-5)", f"=AVERAGE({rng_csat})", "0.00", False),
    ]
    cards_row2 = [
        (1, "AVG RESOLUTION (HRS)", f'=AVERAGEIF({rng_status},"Resolved",{rng_res_hrs})', "0.0", False),
        (4, "AVG FIRST RESPONSE (MIN)", f"=AVERAGE({rng_fr})", "0.0", False),
        (7, "SLA BREACHED TICKETS", f'=COUNTIF({rng_sla},"Yes")', "#,##0", False),
        (10, "RESOLUTION RATE %", f'=IFERROR(COUNTIF({rng_status},"Resolved")/COUNTA({rng_id}),0)', "0.0%", False),
        (13, "REOPEN RATE %", f'=IFERROR(COUNTIF({rng_reopen},"Yes")/COUNTA({rng_id}),0)', "0.0%", False),
    ]

    for col, label, formula, fmt, accent in cards_row1:
        _add_kpi_card(ws, col, 4, label, formula, fmt, accent)
    for col, label, formula, fmt, accent in cards_row2:
        _add_kpi_card(ws, col, 8, label, formula, fmt, accent)

    for c in range(1, 15):
        ws.column_dimensions[get_column_letter(c)].width = 13.0
    # Narrow spacer columns between KPI cards
    for spacer_col in (3, 6, 9, 12):
        ws.column_dimensions[get_column_letter(spacer_col)].width = 3.0

    tbl_ws = wb["Analytics_Tables"]
    agent_ws = wb["Agent_Performance"]

    # Chart 1: Monthly Ticket Volume Trend (Line Chart)
    m_b = bounds["monthly"]
    c1 = LineChart()
    c1.title = "Monthly Ticket Volume Trend"
    c1.style = 10
    c1.y_axis.title = "Tickets"
    c1.x_axis.title = "Month"
    data1 = Reference(tbl_ws, min_col=2, min_row=m_b["header_row"], max_row=m_b["last_data_row"])
    cats1 = Reference(tbl_ws, min_col=1, min_row=m_b["first_data_row"], max_row=m_b["last_data_row"])
    c1.add_data(data1, titles_from_data=True)
    c1.set_categories(cats1)
    c1.legend = None
    c1.width = 18
    c1.height = 9.5
    ws.add_chart(c1, "A12")

    # Chart 2: Tickets by Complaint Category (Bar Chart)
    cat_b = bounds["category"]
    c2 = BarChart()
    c2.type = "bar"
    c2.title = "Complaints by Category (Total vs Resolved)"
    c2.style = 10
    c2.x_axis.title = "Tickets"
    data2 = Reference(tbl_ws, min_col=2, max_col=3, min_row=cat_b["header_row"], max_row=cat_b["last_data_row"])
    cats2 = Reference(tbl_ws, min_col=1, min_row=cat_b["first_data_row"], max_row=cat_b["last_data_row"])
    c2.add_data(data2, titles_from_data=True)
    c2.set_categories(cats2)
    c2.width = 18
    c2.height = 9.5
    ws.add_chart(c2, "H12")

    # Chart 3: Priority Distribution & SLA Breaches (Clustered Column Chart)
    p_b = bounds["priority"]
    c3 = BarChart()
    c3.type = "col"
    c3.title = "Priority Distribution & SLA Breaches"
    c3.style = 10
    c3.y_axis.title = "Tickets"
    data3_tot = Reference(tbl_ws, min_col=2, min_row=p_b["header_row"], max_row=p_b["last_data_row"])
    data3_br = Reference(tbl_ws, min_col=8, min_row=p_b["header_row"], max_row=p_b["last_data_row"])
    cats3 = Reference(tbl_ws, min_col=1, min_row=p_b["first_data_row"], max_row=p_b["last_data_row"])
    c3.add_data(data3_tot, titles_from_data=True)
    c3.add_data(data3_br, titles_from_data=True)
    c3.set_categories(cats3)
    c3.width = 18
    c3.height = 9.5
    ws.add_chart(c3, "A31")

    # Chart 4: Support Channel Share (Doughnut Chart)
    ch_b = bounds["channel"]
    c4 = DoughnutChart()
    c4.title = "Ticket Share by Support Channel"
    c4.style = 10
    data4 = Reference(tbl_ws, min_col=2, min_row=ch_b["header_row"], max_row=ch_b["last_data_row"])
    cats4 = Reference(tbl_ws, min_col=1, min_row=ch_b["first_data_row"], max_row=ch_b["last_data_row"])
    c4.add_data(data4, titles_from_data=True)
    c4.set_categories(cats4)
    c4.width = 18
    c4.height = 9.5
    ws.add_chart(c4, "H31")

    # Chart 5: Top 10 Agents by SLA Compliance %
    c5 = BarChart()
    c5.type = "bar"
    c5.title = "Top 10 Agents – SLA Compliance %"
    c5.style = 10
    data5 = Reference(agent_ws, min_col=9, min_row=agent_bounds["header_row"], max_row=agent_bounds["first_data_row"] + 9)
    cats5 = Reference(agent_ws, min_col=1, min_row=agent_bounds["first_data_row"], max_row=agent_bounds["first_data_row"] + 9)
    c5.add_data(data5, titles_from_data=True)
    c5.set_categories(cats5)
    c5.legend = None
    c5.width = 18
    c5.height = 9.5
    ws.add_chart(c5, "A50")

    # Chart 6: Top 8 Issue Types by Volume
    i_b = bounds["issue_type"]
    c6 = BarChart()
    c6.type = "bar"
    c6.title = "Top Issue Types by Volume"
    c6.style = 10
    data6 = Reference(tbl_ws, min_col=2, min_row=i_b["header_row"], max_row=i_b["first_data_row"] + 7)
    cats6 = Reference(tbl_ws, min_col=1, min_row=i_b["first_data_row"], max_row=i_b["first_data_row"] + 7)
    c6.add_data(data6, titles_from_data=True)
    c6.set_categories(cats6)
    c6.legend = None
    c6.width = 18
    c6.height = 9.5
    ws.add_chart(c6, "H50")


def generate_excel_dashboard(
    cleaned_csv_path: Path | None = None,
    output_xlsx_path: Path | None = None,
) -> Dict[str, Any]:
    """Generate the complete interactive Excel dashboard workbook."""
    ensure_directories()
    csv_path = cleaned_csv_path or CLEANED_CSV_PATH
    xlsx_path = output_xlsx_path or DASHBOARD_XLSX_PATH

    if not csv_path.exists():
        raise FileNotFoundError(f"Cleaned CSV not found at {csv_path}.")

    print(f"[Excel Dashboard] Building workbook from: {csv_path}")
    df = pd.read_csv(csv_path)

    wb = Workbook()
    # Remove default blank sheet
    wb.remove(wb.active)

    last_ticket_row = _build_tickets_sheet(wb, df)
    bounds = _build_analytics_tables_sheet(wb, df, last_ticket_row)
    agent_bounds = _build_agent_sheet(wb, df, last_ticket_row)
    _build_executive_dashboard(wb, last_ticket_row, bounds, agent_bounds)

    wb.save(xlsx_path)
    print(f"[Excel Dashboard] Saved interactive workbook to: {xlsx_path}")

    # On Windows with Microsoft Excel installed, optionally inject native PivotTables & Slicers
    pivots_added = False
    pivot_script = Path(__file__).resolve().parent / "add_excel_pivots.ps1"
    if platform.system() == "Windows" and pivot_script.exists():
        try:
            res = subprocess.run(
                [
                    "powershell",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    str(pivot_script),
                    "-WorkbookPath",
                    str(xlsx_path),
                ],
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
            if res.returncode == 0:
                pivots_added = True
                print("[Excel Dashboard] Added native Excel PivotTables & Slicers (`Pivot_Analysis`).")
            else:
                print(
                    "[Excel Dashboard] Skipped optional Excel PivotTable injection "
                    f"(Excel COM returned code {res.returncode})."
                )
        except Exception as exc:  # pragma: no cover - optional Windows Excel enhancement
            print(f"[Excel Dashboard] Optional PivotTable step skipped: {exc}")

    return {
        "workbook_path": str(xlsx_path),
        "sheets": wb.sheetnames,
        "ticket_rows": len(df),
        "pivots_added": pivots_added,
    }


if __name__ == "__main__":
    generate_excel_dashboard()

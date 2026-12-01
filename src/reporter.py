from io import BytesIO
from pathlib import Path
from typing import Any
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from src.config import ISSUE_COLUMNS, REQUIRED_COLUMNS


def _style_sheet(ws: Any, df: pd.DataFrame) -> None:
    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    ws.append(list(df.columns))
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font

    for _, row in df.iterrows():
        ws.append([None if pd.isna(v) else v for v in row.tolist()])

    for col_cells in ws.columns:
        col_letter = col_cells[0].column_letter
        max_len = max(len(str(c.value or "")) for c in col_cells)
        ws.column_dimensions[col_letter].width = min(max(max_len + 4, 14), 48)


def build_consolidated_workbook_bytes(
    consolidated_df: pd.DataFrame,
    summary_df: pd.DataFrame,
) -> bytes:
    wb = Workbook()
    ws_data = wb.active
    ws_data.title = "Consolidated_Data"
    _style_sheet(
        ws_data,
        consolidated_df if not consolidated_df.empty else pd.DataFrame(columns=REQUIRED_COLUMNS),
    )

    ws_summary = wb.create_sheet(title="Country_Summary")
    _style_sheet(ws_summary, summary_df)

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()


def build_issues_workbook_bytes(issues: list[dict[str, Any]]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Validation_Issues"

    if issues:
        issues_df = pd.DataFrame(issues, columns=ISSUE_COLUMNS)
    else:
        issues_df = pd.DataFrame(
            [
                {
                    "Source_File": "ALL_INPUTS",
                    "Row_Number": 0,
                    "Column": "-",
                    "Rule": "NO_ISSUES_FOUND",
                    "Details": "All submitted records passed validation rules.",
                }
            ],
            columns=ISSUE_COLUMNS,
        )

    _style_sheet(ws, issues_df)

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()


def write_bytes_to_file(content: bytes, target_path: Path) -> Path:
    target_path.parent.mkdir(parents=True, exist_ok=True)
    target_path.write_bytes(content)
    return target_path

import re
from typing import Any
import pandas as pd

from src.config import (
    MAX_YEAR,
    MIN_YEAR,
    NUMERIC_COLUMNS,
    REQUIRED_COLUMNS,
)

COUNTRY_CODE_PATTERN = re.compile(r"^[A-Z]{2,3}$")


def _is_blank(val: Any) -> bool:
    if val is None or (isinstance(val, float) and pd.isna(val)) or pd.isna(val):
        return True
    return str(val).strip() == ""


def _parse_number(val: Any) -> tuple[bool, float | None]:
    if _is_blank(val):
        return False, None
    if isinstance(val, bool):
        return False, None
    try:
        num = float(val)
        if pd.isna(num) or num in (float("inf"), float("-inf")):
            return False, None
        return True, num
    except (ValueError, TypeError):
        return False, None


def validate_dataframe(
    df: pd.DataFrame,
    source_file: str,
    seen_keys: set[tuple[str, int, str]] | None = None,
) -> tuple[pd.DataFrame, list[dict[str, Any]]]:
    if seen_keys is None:
        seen_keys = set()

    issues: list[dict[str, Any]] = []
    work_df = df.copy()
    work_df.columns = [str(col).strip() for col in work_df.columns]

    missing_cols = [col for col in REQUIRED_COLUMNS if col not in work_df.columns]
    if missing_cols:
        issues.append(
            {
                "Source_File": source_file,
                "Row_Number": 1,
                "Column": ", ".join(missing_cols),
                "Rule": "MISSING_REQUIRED_COLUMNS",
                "Details": f"Missing required columns: {', '.join(missing_cols)}",
            }
        )
        return pd.DataFrame(columns=REQUIRED_COLUMNS), issues

    if work_df.empty:
        issues.append(
            {
                "Source_File": source_file,
                "Row_Number": 0,
                "Column": "ALL",
                "Rule": "EMPTY_FILE",
                "Details": "No data rows found in sheet.",
            }
        )
        return pd.DataFrame(columns=REQUIRED_COLUMNS), issues

    valid_rows: list[dict[str, Any]] = []

    for idx, row in work_df.iterrows():
        excel_row_num = int(idx) + 2
        row_has_error = False

        raw_country = row.get("Country_Code")
        raw_region = row.get("Region")

        country_clean = "" if _is_blank(raw_country) else str(raw_country).strip().upper()
        region_clean = "" if _is_blank(raw_region) else str(raw_region).strip()

        if not country_clean:
            issues.append(
                {
                    "Source_File": source_file,
                    "Row_Number": excel_row_num,
                    "Column": "Country_Code",
                    "Rule": "REQUIRED_FIELD_EMPTY",
                    "Details": "Country_Code is missing or blank.",
                }
            )
            row_has_error = True
        elif not COUNTRY_CODE_PATTERN.match(country_clean):
            issues.append(
                {
                    "Source_File": source_file,
                    "Row_Number": excel_row_num,
                    "Column": "Country_Code",
                    "Rule": "INVALID_COUNTRY_CODE",
                    "Details": f"Invalid Country_Code '{raw_country}'. Expected 2-3 letters.",
                }
            )
            row_has_error = True

        if not region_clean:
            issues.append(
                {
                    "Source_File": source_file,
                    "Row_Number": excel_row_num,
                    "Column": "Region",
                    "Rule": "REQUIRED_FIELD_EMPTY",
                    "Details": "Region is missing or blank.",
                }
            )
            row_has_error = True

        parsed_nums: dict[str, float] = {}
        for col in NUMERIC_COLUMNS:
            ok, num_val = _parse_number(row.get(col))
            if not ok or num_val is None:
                issues.append(
                    {
                        "Source_File": source_file,
                        "Row_Number": excel_row_num,
                        "Column": col,
                        "Rule": "INVALID_NUMERIC_TYPE",
                        "Details": f"Non-numeric or missing value '{row.get(col)}' in {col}.",
                    }
                )
                row_has_error = True
            elif num_val < 0:
                issues.append(
                    {
                        "Source_File": source_file,
                        "Row_Number": excel_row_num,
                        "Column": col,
                        "Rule": "NEGATIVE_VALUE",
                        "Details": f"Negative value ({num_val}) not allowed in {col}.",
                    }
                )
                row_has_error = True
            else:
                parsed_nums[col] = num_val

        year_int: int | None = None
        if "Year" in parsed_nums:
            yr = parsed_nums["Year"]
            if not yr.is_integer():
                issues.append(
                    {
                        "Source_File": source_file,
                        "Row_Number": excel_row_num,
                        "Column": "Year",
                        "Rule": "INVALID_YEAR_RANGE",
                        "Details": f"Year '{yr}' must be a whole number.",
                    }
                )
                row_has_error = True
            else:
                year_int = int(yr)
                if year_int < MIN_YEAR or year_int > MAX_YEAR:
                    issues.append(
                        {
                            "Source_File": source_file,
                            "Row_Number": excel_row_num,
                            "Column": "Year",
                            "Rule": "INVALID_YEAR_RANGE",
                            "Details": f"Year {year_int} outside allowed range [{MIN_YEAR}, {MAX_YEAR}].",
                        }
                    )
                    row_has_error = True

        if "Students_Total" in parsed_nums and "Female_Students" in parsed_nums:
            if parsed_nums["Female_Students"] > parsed_nums["Students_Total"]:
                issues.append(
                    {
                        "Source_File": source_file,
                        "Row_Number": excel_row_num,
                        "Column": "Female_Students",
                        "Rule": "FEMALE_EXCEEDS_TOTAL",
                        "Details": (
                            f"Female_Students ({parsed_nums['Female_Students']}) exceeds "
                            f"Students_Total ({parsed_nums['Students_Total']})."
                        ),
                    }
                )
                row_has_error = True

        if not row_has_error and year_int is not None:
            key = (country_clean, year_int, region_clean.lower())
            if key in seen_keys:
                issues.append(
                    {
                        "Source_File": source_file,
                        "Row_Number": excel_row_num,
                        "Column": "Country_Code, Year, Region",
                        "Rule": "DUPLICATE_RECORD",
                        "Details": f"Duplicate record for ({country_clean}, {year_int}, '{region_clean}').",
                    }
                )
                row_has_error = True
            else:
                seen_keys.add(key)

        if not row_has_error and year_int is not None:
            valid_rows.append(
                {
                    "Country_Code": country_clean,
                    "Year": year_int,
                    "Region": region_clean,
                    "School_Count": int(round(parsed_nums["School_Count"])),
                    "Students_Total": int(round(parsed_nums["Students_Total"])),
                    "Female_Students": int(round(parsed_nums["Female_Students"])),
                    "Teachers_Total": int(round(parsed_nums["Teachers_Total"])),
                }
            )

    return pd.DataFrame(valid_rows, columns=REQUIRED_COLUMNS), issues

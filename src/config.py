from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"
RAW_SUBMISSIONS_DIR = DATA_DIR / "raw_submissions"
PROCESSED_DIR = DATA_DIR / "processed"
VALIDATION_REPORTS_DIR = DATA_DIR / "validation_reports"
TEMPLATES_DIR = BASE_DIR / "templates"
LOGS_DIR = BASE_DIR / "logs"

TEMPLATE_FILE = TEMPLATES_DIR / "survey_template.xlsx"
LOG_FILE = LOGS_DIR / "pipeline.log"

REQUIRED_COLUMNS: list[str] = [
    "Country_Code",
    "Year",
    "Region",
    "School_Count",
    "Students_Total",
    "Female_Students",
    "Teachers_Total",
]

NUMERIC_COLUMNS: list[str] = [
    "Year",
    "School_Count",
    "Students_Total",
    "Female_Students",
    "Teachers_Total",
]

UNIQUE_KEY_COLUMNS: list[str] = [
    "Country_Code",
    "Year",
    "Region",
]

MIN_YEAR: int = 2000
MAX_YEAR: int = 2030

ISSUE_COLUMNS: list[str] = [
    "Source_File",
    "Row_Number",
    "Column",
    "Rule",
    "Details",
]

from datetime import datetime
import logging
import pandas as pd

from src.config import (
    LOGS_DIR,
    PROCESSED_DIR,
    RAW_SUBMISSIONS_DIR,
    VALIDATION_REPORTS_DIR,
)
from src.consolidator import consolidate_and_summarize
from src.mock_data_generator import save_template_file
from src.reporter import (
    build_consolidated_workbook_bytes,
    build_issues_workbook_bytes,
    write_bytes_to_file,
)
from src.validator import validate_dataframe


def setup_logger() -> logging.Logger:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log_path = LOGS_DIR / "pipeline.log"
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.FileHandler(log_path, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )
    return logging.getLogger("survey_pipeline")


def run() -> None:
    logger = setup_logger()
    RAW_SUBMISSIONS_DIR.mkdir(parents=True, exist_ok=True)
    save_template_file()

    files = sorted(RAW_SUBMISSIONS_DIR.glob("*.xlsx"))
    if not files:
        logger.warning("No .xlsx files found in %s", RAW_SUBMISSIONS_DIR)
        return

    seen_keys: set[tuple[str, int, str]] = set()
    valid_frames: list[pd.DataFrame] = []
    all_issues: list[dict[str, object]] = []

    for file_path in files:
        logger.info("Validating %s", file_path.name)
        try:
            df = pd.read_excel(file_path, engine="openpyxl")
            valid_df, file_issues = validate_dataframe(df, file_path.name, seen_keys=seen_keys)
            valid_frames.append(valid_df)
            all_issues.extend(file_issues)
            logger.info(
                "%s -> Valid rows: %d, Issues: %d",
                file_path.name,
                len(valid_df),
                len(file_issues),
            )
        except Exception as exc:
            logger.error("Failed to process %s: %s", file_path.name, exc)
            all_issues.append(
                {
                    "Source_File": file_path.name,
                    "Row_Number": 0,
                    "Column": "FILE",
                    "Rule": "FILE_READ_ERROR",
                    "Details": str(exc),
                }
            )

    consolidated_df, summary_df = consolidate_and_summarize(valid_frames)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    out_consolidated = PROCESSED_DIR / f"consolidated_survey_{timestamp}.xlsx"
    out_issues = VALIDATION_REPORTS_DIR / f"validation_issues_{timestamp}.xlsx"

    write_bytes_to_file(
        build_consolidated_workbook_bytes(consolidated_df, summary_df),
        out_consolidated,
    )
    write_bytes_to_file(
        build_issues_workbook_bytes(all_issues),
        out_issues,
    )

    logger.info("Saved consolidated report: %s", out_consolidated)
    logger.info("Saved validation report: %s", out_issues)


if __name__ == "__main__":
    run()

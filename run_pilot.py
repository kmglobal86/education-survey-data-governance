import logging
import pandas as pd
from src.config import LOG_FILE, RAW_SUBMISSIONS_DIR
from src.consolidator import consolidate_and_summarize
from src.mock_data_generator import generate_sample_submissions
from src.reporter import export_reports
from src.validator import validate_dataframe


def setup_logging() -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=LOG_FILE,
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        force=True,
    )


def main() -> None:
    setup_logging()
    logging.info("Starting Edu Survey Automation Pilot pipeline.")

    generate_sample_submissions()

    excel_files = sorted(RAW_SUBMISSIONS_DIR.glob("*.xlsx"))
    if not excel_files:
        logging.warning(f"No .xlsx files found in {RAW_SUBMISSIONS_DIR}")
        print(f"No .xlsx files found in {RAW_SUBMISSIONS_DIR}")
        return

    all_valid_frames: list[pd.DataFrame] = []
    all_issues: list[dict] = []

    for file_path in excel_files:
        df_raw = pd.read_excel(file_path)
        valid_df, file_issues = validate_dataframe(df_raw, source_file=file_path.name)
        all_valid_frames.append(valid_df)
        all_issues.extend(file_issues)

    consolidated_df, summary_df = consolidate_and_summarize(all_valid_frames)
    consolidated_path, issues_path = export_reports(consolidated_df, summary_df, all_issues)

    logging.info(f"Pipeline finished. Consolidated report: {consolidated_path} | Issues report: {issues_path}")
    print(f"Done! Consolidated report: {consolidated_path}")
    print(f"Validation issues report: {issues_path}")


if __name__ == "__main__":
    main()

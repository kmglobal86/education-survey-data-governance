\# Business Requirements Document (BRD)



\*\*Project Title:\*\* Education Survey Data Governance, Validation, Consolidation \& Reporting System



\*\*Document Version:\*\* 2.0



\*\*Target Domain:\*\* Education Survey Data Governance, Indicator Reporting \& Template Automation



\---



\## 1. Executive Summary



Manual validation, consolidation, and indicator calculation across multiple Excel survey submissions from different countries, regions, or reporting units are slow and prone to human, formatting, or logical errors.



This system provides a repeatable, auditable workflow that:



\* Validates incoming submission files against a defined schema, reference rules, and logical checks.

\* Detects duplicate records and isolates invalid entries with full row-level traceability.

\* Consolidates valid records into standardized datasets and summary tables with key educational indicators for reporting and review.



\---



\## 2. Business Objectives



\* \*\*Automate Data Quality \& Logical Checks:\*\* Detect missing columns, empty mandatory fields, invalid numeric values, negative figures, out-of-range years, invalid country codes, and logical inconsistencies automatically.

\* \*\*Prevent Double Counting:\*\* Identify duplicate `(Country\_Code, Year, Region)` records across single or multiple submission files.

\* \*\*Generate Key Summary Indicators:\*\* Calculate clear aggregate metrics and core educational ratios (such as female student share and pupil-teacher ratio) alongside raw totals.

\* \*\*Ensure Auditability \& Usability:\*\* Provide transparent validation issue reports, execution logs, and a simple browser-based workflow accessible to non-technical users without payment barriers.



\---



\## 3. Scope



\### In Scope



\* Master Excel template schema definition (`REQUIRED\_COLUMNS` and `NUMERIC\_COLUMNS`) and downloadable template support.

\* Sample/demo dataset generation for testing and walkthroughs.

\* Schema, field-level, range/code, logical, and duplicate record validation.

\* Consolidation of valid rows into `Consolidated\_Data` and `Country\_Summary` (including derived indicators).

\* Export of formatted Excel reports (`Consolidated` and `Validation Issues`), execution logs, and a browser-based user interface (`Streamlit`).



\### Out of Scope (Current Release)



\* Paid licensing, user billing, or multi-tenant commercial subscriptions.

\* Full external ERP or production database integration.

\* Advanced statistical modeling, econometric estimation, or automated data imputation.



\---



\## 4. Stakeholders \& Responsibilities



| Role | Responsibility |

| --- | --- |

| \*\*Survey / Data Operations Lead\*\* | Defines reporting templates, code/year standards, and validation rules; reviews summary indicators. |

| \*\*Business Systems Analyst (BSA)\*\* | Documents business requirements, maps validation and indicator rules, and defines audit/reporting standards. |

| \*\*Solutions / Automation Engineer\*\* | Builds, tests, and maintains the validation, consolidation, reporting, and web interface components. |

| \*\*Data Reviewers / End Users\*\* | Downloads templates, uploads submission files, reviews error details, and downloads clean reports. |



\---



\## 5. Functional Requirements



| ID | Requirement | Description | Priority |

| --- | --- | --- | --- |

| \*\*FR-01\*\* | \*\*Template \& Demo Data Support\*\* | Provide a standard Excel template (`survey\_template.xlsx`) and optional demo submission data for quick verification. | High |

| \*\*FR-02\*\* | \*\*Schema Validation\*\* | Verify all `REQUIRED\_COLUMNS` exist in each uploaded/input file; log `MISSING\_REQUIRED\_COLUMNS` if absent. | High |

| \*\*FR-03\*\* | \*\*Mandatory Field Check\*\* | Flag rows where `Country\_Code` or `Region` is missing or blank (`REQUIRED\_FIELD\_EMPTY`). | High |

| \*\*FR-04\*\* | \*\*Code \& Year Range Check\*\* | Validate `Country\_Code` format (2–3 letters) and `Year` within configured bounds (`MIN\_YEAR` to `MAX\_YEAR`). | High |

| \*\*FR-05\*\* | \*\*Numeric \& Range Check\*\* | Validate `NUMERIC\_COLUMNS` as valid numbers (`INVALID\_NUMERIC\_TYPE`) and non-negative (`NEGATIVE\_VALUE`). | High |

| \*\*FR-06\*\* | \*\*Logical Consistency Check\*\* | Ensure `Female\_Students` does not exceed `Students\_Total`; flag violations as `FEMALE\_EXCEEDS\_TOTAL`. | High |

| \*\*FR-07\*\* | \*\*Duplicate Record Detection\*\* | Detect duplicate `(Country\_Code, Year, Region)` entries within or across submissions (`DUPLICATE\_RECORD`). | High |

| \*\*FR-08\*\* | \*\*Error Isolation\*\* | Exclude invalid or duplicate records from consolidated data and capture them in the validation issues report. | High |

| \*\*FR-09\*\* | \*\*Consolidation \& Indicator Summary\*\* | Merge valid rows, standardize text fields, aggregate totals by `Country\_Code` and `Year`, and compute `Female\_Share\_Pct` and `Pupil\_Teacher\_Ratio`. | High |

| \*\*FR-10\*\* | \*\*Report Export \& Web UI\*\* | Allow users to run validation/consolidation via a clean web UI or script and download formatted `.xlsx` reports plus logs. | High |



\---



\## 6. Non-Functional Requirements



\* \*\*Accessibility \& Free Use:\*\* Usable by individuals, NGOs, educational teams, and office staff at zero cost through a clear browser interface.

\* \*\*Session \& File Safety:\*\* Process uploaded files cleanly without altering original source files or mixing data across user sessions.

\* \*\*Traceability:\*\* Record `Source\_File`, `Row\_Number`, `Column`, `Rule`, and `Details` for every reported issue.

\* \*\*Maintainability:\*\* Keep column definitions, year bounds, and paths centralized in configuration (`src/config.py`).



\---



\## 7. Validation \& Indicator Rules Matrix



| Rule / Metric Code | Condition / Formula | Handling / Output Action |

| --- | --- | --- |

| `MISSING\_REQUIRED\_COLUMNS` | One or more required columns missing | Stop valid row extraction for file; log issue |

| `REQUIRED\_FIELD\_EMPTY` | `Country\_Code` or `Region` is blank/null | Exclude row from valid data; log issue |

| `INVALID\_COUNTRY\_CODE` | `Country\_Code` is not 2–3 alphabetic characters | Exclude row from valid data; log issue |

| `INVALID\_YEAR\_RANGE` | `Year` outside `\[MIN\_YEAR, MAX\_YEAR]` | Exclude row from valid data; log issue |

| `INVALID\_NUMERIC\_TYPE` | Value in numeric column is not a valid number | Exclude row from valid data; log issue |

| `NEGATIVE\_VALUE` | Numeric value is less than `0` | Exclude row from valid data; log issue |

| `FEMALE\_EXCEEDS\_TOTAL` | `Female\_Students` greater than `Students\_Total` | Exclude row from valid data; log issue |

| `DUPLICATE\_RECORD` | Same `(Country\_Code, Year, Region)` appears more than once | Exclude duplicate row from valid data; log issue |

| `Female\_Share\_Pct` | `(Total\_Female\_Students / Total\_Students) \* 100` (when `Total\_Students > 0`) | Included in `Country\_Summary` sheet |

| `Pupil\_Teacher\_Ratio` | `Total\_Students / Total\_Teachers` (when `Total\_Teachers > 0`) | Included in `Country\_Summary` sheet |



\---



\## 8. Acceptance Criteria



\* Uploaded or sample `.xlsx` files process cleanly without unhandled exceptions.

\* Invalid, out-of-range, logically inconsistent, or duplicate records are excluded from `Consolidated\_Data` and listed in the validation issues report with row and rule details.

\* `Consolidated\_Data` contains clean records, and `Country\_Summary` displays accurate totals alongside `Female\_Share\_Pct` and `Pupil\_Teacher\_Ratio`.

\* Users can download both the consolidated workbook and the validation issues workbook directly.



\---



\## 9. Future Enhancements



\* Support custom column mapping or configurable rules directly from the UI.

\* Add reference lookup tables (such as official country lists or approved region codes).

\* Provide interactive visual charts in the web interface for quick summary review.


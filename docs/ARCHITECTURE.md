\# Technical Architecture Document (TAD)



\*\*Project Title:\*\* Education Survey Data Governance, Validation, Consolidation \& Reporting System



\*\*Document Version:\*\* 1.0



\*\*Target Environment:\*\* Python 3.15+, Streamlit Web UI, Local \& Cloud Deployment (Community Cloud / Render)



\---



\## 1. Architectural Overview \& Design Principles



This system is designed as a \*\*layered, modular, and stateless-session data governance application\*\* that transforms raw multi-unit Excel survey submissions into validated, consolidated datasets and indicator summaries.



\### Core Design Principles



\* \*\*Separation of Concerns:\*\* The UI layer (`app.py`) and CLI runner (`run\_pipeline.py`) remain completely decoupled from core business logic (`src/`).

\* \*\*Dual-Mode I/O Support:\*\* Core processing modules operate on in-memory `DataFrame` and `BytesIO` streams for web users while retaining local file-path support for automated batch execution.

\* \*\*Session Isolation \& Data Privacy:\*\* Uploaded files are processed in memory per browser session without persisting user submissions on the server.

\* \*\*Defensive Input Handling:\*\* Corrupt workbooks, missing sheets, extra header whitespace, non-numeric entries, and duplicate keys are caught gracefully without unhandled runtime crashes.

\* \*\*Auditability by Design:\*\* Every rejected record carries full lineage (`Source\_File`, `Row\_Number`, `Column`, `Rule`, `Details`).



\---



\## 2. System Context \& Layered Architecture



```text

+-----------------------------------------------------------------------+

|                        PRESENTATION / ACCESS LAYER                    |

|   \[ Web Browser UI: app.py (Streamlit) ]   \[ Batch CLI: run\_pipeline ]|

|   - Template Download                      - Folder-based Automation  |

|   - Multi-File Upload / Demo Loader        - Scheduled / Local Runs   |

|   - Live Validation \& Indicator Preview                               |

|   - In-Memory Excel Report Downloads                                  |

+-----------------------------------+-----------------------------------+

&#x20;                                   |

&#x20;                                   v

+-----------------------------------------------------------------------+

|                       APPLICATION ORCHESTRATION                       |

|   - File Ingestion \& Sheet Verification (openpyxl / pandas)           |

|   - Cross-File Duplicate Registry (seen\_keys set)                     |

|   - Execution Metrics \& Session State Management                      |

+-----------------------------------+-----------------------------------+

&#x20;                                   |

&#x20;                                   v

+-----------------------------------------------------------------------+

|                         CORE DOMAIN ENGINE (src/)                     |

|                                                                       |

|  +------------------+   +--------------------+   +-----------------+  |

|  |  src/config.py   |-->|  src/validator.py  |-->|src/consolidator |  |

|  |  - Schema Rules  |   |  - Schema Check    |   | - Normalization |  |

|  |  - Numeric Cols  |   |  - Mandatory Check |   | - Aggregation   |  |

|  |  - Year Bounds   |   |  - Code/Year Check |   | - SDG Ratios    |  |

|  +------------------+   |  - Logic/Dup Check |   +--------+--------+  |

|                         +--------------------+            |           |

|                                                           v           |

|                                                  +-----------------+  |

|                                                  | src/reporter.py |  |

|                                                  | - Excel Styling |  |

|                                                  | - BytesIO/Disk  |  |

|                                                  +-----------------+  |

+-----------------------------------------------------------------------+



```



\---



\## 3. Repository \& Directory Structure



```text

edu\_survey\_automation\_pilot/

├── app.py                        # Production Streamlit Web UI for end users

├── run\_pipeline.py               # Optional CLI batch runner for local folders

├── requirements.txt              # Pinned runtime dependencies

├── README.md                     # User guide, setup steps, and project overview

├── docs/

│   ├── BRD.md                    # Business Requirements Document (v2.0)

│   └── ARCHITECTURE.md           # Technical Architecture Document (this file)

├── src/

│   ├── \_\_init\_\_.py               # Package initializer

│   ├── config.py                 # Centralized schema, bounds, and path constants

│   ├── validator.py              # Schema, field, range, logical, and duplicate rules

│   ├── consolidator.py           # Text standardization, grouping, and KPI calculation

│   ├── reporter.py               # Formatted Excel workbook builder (in-memory \& disk)

│   └── mock\_data\_generator.py    # Master template \& realistic demo dataset builder

├── templates/

│   └── survey\_template.xlsx      # Standard downloadable input template

├── data/                         # Local workspace (git-ignored for real user data)

│   ├── raw\_submissions/

│   ├── processed/

│   └── validation\_reports/

└── logs/

&#x20;   └── pipeline.log              # Audit trail for CLI/batch runs



```



\---



\## 4. Component Specifications



\### 4.1 `src/config.py` (Configuration \& Governance Rules)



\* Defines `REQUIRED\_COLUMNS`: `Country\_Code`, `Year`, `Region`, `School\_Count`, `Students\_Total`, `Female\_Students`, `Teachers\_Total`.

\* Defines `NUMERIC\_COLUMNS`: `Year`, `School\_Count`, `Students\_Total`, `Female\_Students`, `Teachers\_Total`.

\* Defines `UNIQUE\_KEY\_COLUMNS`: `\["Country\_Code", "Year", "Region"]`.

\* Defines validation bounds: `MIN\_YEAR = 2000`, `MAX\_YEAR = 2030`, and country code length (`2` to `3` alphabetic characters).



\### 4.2 `src/validator.py` (Data Quality \& Quarantine Engine)



Executes a deterministic validation sequence per uploaded file:



1\. \*\*Header Normalization:\*\* Strips leading/trailing whitespace from column headers.

2\. \*\*Schema Gate:\*\* Verifies all `REQUIRED\_COLUMNS` exist. If any are missing, logs `MISSING\_REQUIRED\_COLUMNS` and skips row extraction for that file.

3\. \*\*Row-Level Inspection (1-based Excel row index = `df\_index + 2`):\*\*

\* `REQUIRED\_FIELD\_EMPTY`: `Country\_Code` or `Region` is null or whitespace-only.

\* `INVALID\_COUNTRY\_CODE`: Normalized `Country\_Code` is not 2–3 alphabetic characters (`^\[A-Z]{2,3}$`).

\* `INVALID\_NUMERIC\_TYPE`: Any field in `NUMERIC\_COLUMNS` fails numeric coercion.

\* `NEGATIVE\_VALUE`: Any numeric value is `< 0`.

\* `INVALID\_YEAR\_RANGE`: `Year` falls outside `\[MIN\_YEAR, MAX\_YEAR]` or is non-integer.

\* `FEMALE\_EXCEEDS\_TOTAL`: `Female\_Students > Students\_Total`.

\* `DUPLICATE\_RECORD`: Normalized `(Country\_Code, Year, Region)` already exists in the current batch's `seen\_keys` registry.





4\. \*\*Quarantine Output:\*\* Returns `(valid\_df, issues\_list)` so invalid rows never contaminate downstream totals.



\### 4.3 `src/consolidator.py` (Standardization \& Indicator Engine)



1\. \*\*Normalization:\*\* Uppercases `Country\_Code`, trims `Region`, and casts `Year` to integer.

2\. \*\*Aggregation:\*\* Groups valid records by `\["Country\_Code", "Year"]` to compute:

\* `Regions\_Count` (distinct regions)

\* `Total\_Schools`, `Total\_Students`, `Total\_Female\_Students`, `Total\_Teachers`





3\. \*\*Derived Educational Indicators:\*\*

\* `Female\_Share\_Pct`: `round((Total\_Female\_Students / Total\_Students) \* 100, 2)` when `Total\_Students > 0`, else `0.0`.

\* `Pupil\_Teacher\_Ratio`: `round(Total\_Students / Total\_Teachers, 2)` when `Total\_Teachers > 0`, else `None`.







\### 4.4 `src/reporter.py` (Audit \& Deliverable Generator)



\* Generates two styled `.xlsx` workbooks using `openpyxl`:

1\. \*\*Consolidated Workbook:\*\* Contains `Consolidated\_Data` and `Country\_Summary` sheets with styled headers and auto-fitted column widths.

2\. \*\*Validation Issues Workbook:\*\* Contains `Issues` sheet detailing every rule violation (or an explicit clean-run confirmation row if zero errors exist).





\* Supports returning `BytesIO` buffers directly to Streamlit download buttons as well as writing timestamped files to disk.



\### 4.5 `app.py` (End-User Web Application)



\* \*\*Step 1 — Template \& Demo Access:\*\* Download button for blank `survey\_template.xlsx` + one-click toggle to test with built-in sample submissions (`BD`, `KE`, `VN`).

\* \*\*Step 2 — Multi-File Upload:\*\* Accepts multiple `.xlsx` files simultaneously via `st.file\_uploader`.

\* \*\*Step 3 — Governance Dashboard:\*\* Displays KPI cards (Files Processed, Valid Rows, Quarantined Rows, Issues Found), interactive previews of `Country\_Summary`, `Consolidated\_Data`, and `Validation Issues`.

\* \*\*Step 4 — Direct Export:\*\* One-click download buttons for both Excel deliverables.



\---



\## 5. End-to-End Data Flow



```text

\[User Uploads .xlsx Files] (or Loads Built-in Demo Dataset)

&#x20;         │

&#x20;         ▼

\[Read Workbook Safely] ──(Corrupt / Empty File)──► \[Log FILE\_READ\_ERROR Issue]

&#x20;         │

&#x20;         ▼

\[Validate Schema \& Rows] ──(Rule Violation)──────► \[Quarantine Row + Append to Issues]

&#x20;         │

&#x20;   (Valid Rows)

&#x20;         ▼

\[Standardize \& Consolidate]

&#x20;         │

&#x20;         ▼

\[Compute Country/Year Totals \& SDG-Style Indicators]

&#x20;         │

&#x20;         ▼

\[Render Interactive Tables + Generate In-Memory .xlsx Buffers]

&#x20;         │

&#x20;         ▼

\[User Downloads Consolidated Report \& Validation Issues Report]



```



\---



\## 6. Error Handling \& Edge-Case Strategy



| Scenario | System Behavior |

| --- | --- |

| \*\*Corrupt or non-Excel file\*\* | Caught via exception handler; logged as `FILE\_READ\_ERROR` without stopping remaining files. |

| \*\*Empty worksheet (0 data rows)\*\* | Logged as `EMPTY\_FILE` warning/issue; skipped safely without crashing consolidation. |

| \*\*Division by zero in indicators\*\* | Guarded checks prevent `ZeroDivisionError` when `Total\_Students == 0` or `Total\_Teachers == 0`. |

| \*\*All rows invalid across all files\*\* | Consolidated report exports valid headers cleanly; user still receives full `Validation Issues` workbook. |

| \*\*Extra whitespace in headers/cells\*\* | Automatically stripped before schema and duplicate key evaluation. |



\---



\## 7. Security, Privacy \& Deployment Architecture



\* \*\*Zero Server-Side Data Retention (Web Mode):\*\* Uploaded files reside strictly in Python process memory (`BytesIO`) for the active Streamlit session and are garbage-collected when the session ends.

\* \*\*Repository Hygiene:\*\* `.gitignore` excludes `venv/`, `data/raw\_submissions/`, `data/processed/`, `data/validation\_reports/`, and `logs/` so no real user data is ever committed.

\* \*\*Deployment Target:\*\* Compatible with \*\*Streamlit Community Cloud\*\* or \*\*Render\*\* directly from GitHub using `streamlit run app.py`.


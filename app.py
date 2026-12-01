from datetime import datetime
from io import BytesIO
from typing import Any
import altair as alt
import pandas as pd
import streamlit as st

from src.config import MAX_YEAR, MIN_YEAR, REQUIRED_COLUMNS
from src.consolidator import consolidate_and_summarize
from src.mock_data_generator import create_template_bytes, get_demo_submissions
from src.reporter import build_consolidated_workbook_bytes, build_issues_workbook_bytes
from src.validator import validate_dataframe

st.set_page_config(
    page_title="Survey Data Governance & Consolidation",
    page_icon="📊",
    layout="wide",
)

st.markdown(
    """
    <style>
        .main-header {
            padding: 1.2rem 1.5rem;
            border-radius: 10px;
            background: linear-gradient(90deg, #0f2942 0%, #1d4ed8 100%);
            color: #ffffff;
            margin-bottom: 1rem;
        }
        .main-header h1 {
            color: #ffffff;
            font-size: 1.75rem;
            margin: 0 0 0.3rem 0;
        }
        .main-header p {
            color: #e2e8f0;
            margin: 0;
            font-size: 0.95rem;
        }
        .help-card {
            padding: 0.9rem 1.1rem;
            border-radius: 8px;
            background-color: #f8fafc;
            border: 1px solid #e2e8f0;
            margin-bottom: 1rem;
        }
        .footer-box {
            margin-top: 2rem;
            padding: 1rem 1.2rem;
            border-top: 1px solid #e2e8f0;
            color: #475569;
            font-size: 0.88rem;
            text-align: center;
        }
        .footer-box a {
            color: #1d4ed8;
            text-decoration: none;
            font-weight: 600;
        }
        .footer-box a:hover {
            text-decoration: underline;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="main-header">
        <h1>📊 Education Survey Data Governance & Consolidation</h1>
        <p>Validate multi-unit Excel submissions, isolate errors & duplicates, and generate indicator summaries without coding.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("1. Template & Demo")
    st.download_button(
        label="⬇️ Download Excel Template",
        data=create_template_bytes(),
        file_name="survey_template.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        width="stretch",
    )

    use_demo = st.checkbox("Load built-in demo submissions", value=False)
    st.divider()

    st.subheader("Validation Rules Summary")
    st.markdown(
        f"""
        - **Country_Code:** 2–3 letters (e.g., `BGD`, `KEN`)
        - **Year:** Whole number between `{MIN_YEAR}` and `{MAX_YEAR}`
        - **Numbers:** Non-negative values only
        - **Logic:** `Female_Students` ≤ `Students_Total`
        - **Duplicates:** Same `Country_Code + Year + Region` is flagged
        """
    )
    st.divider()
    st.caption(
        "🔒 Privacy Note: Files are processed in active session memory and are not stored in a database."
    )

with st.expander("📖 Quick User Guide (How to Use in 3 Steps)", expanded=False):
    g1, g2, g3 = st.columns(3)
    with g1:
        st.markdown("**Step 1: Get Template**")
        st.write(
            "Download `survey_template.xlsx` from the sidebar so your submission columns match the required schema."
        )
    with g2:
        st.markdown("**Step 2: Upload `.xlsx` Files**")
        st.write(
            "Select one or more Excel files (or tick **Load built-in demo submissions** to test immediately)."
        )
    with g3:
        st.markdown("**Step 3: Review & Export**")
        st.write(
            "Inspect valid indicators and row-level issues on screen, then download the formatted `.xlsx` reports."
        )

uploaded_files = st.file_uploader(
    "2. Upload one or more `.xlsx` survey submission files",
    type=["xlsx"],
    accept_multiple_files=True,
    help="Each workbook should use the standard survey template columns.",
)

inputs: list[tuple[str, bytes]] = []
if use_demo:
    for fname, content in get_demo_submissions().items():
        inputs.append((fname, content))

if uploaded_files:
    for uf in uploaded_files:
        inputs.append((uf.name, uf.getvalue()))

if not inputs:
    st.markdown(
        '<div class="help-card"><strong>Ready to start:</strong> Upload your <code>.xlsx</code> submission files above or enable <strong>Load built-in demo submissions</strong> in the sidebar to see live validation and indicator results.</div>',
        unsafe_allow_html=True,
    )
    st.markdown("### Required Template Columns")
    st.dataframe(
        pd.DataFrame(
            {
                "Column_Name": REQUIRED_COLUMNS,
                "Type": [
                    "Text (2-3 letters)",
                    f"Integer ({MIN_YEAR}-{MAX_YEAR})",
                    "Text (Required)",
                    "Non-negative Number",
                    "Non-negative Number",
                    "Non-negative Number (≤ Total)",
                    "Non-negative Number",
                ],
            }
        ),
        hide_index=True,
        width="stretch",
    )
else:
    seen_keys: set[tuple[str, int, str]] = set()
    valid_frames: list[pd.DataFrame] = []
    all_issues: list[dict[str, Any]] = []
    total_raw_rows = 0

    for fname, raw_bytes in inputs:
        try:
            df = pd.read_excel(BytesIO(raw_bytes), engine="openpyxl")
            total_raw_rows += len(df)
            v_df, file_issues = validate_dataframe(df, fname, seen_keys=seen_keys)
            valid_frames.append(v_df)
            all_issues.extend(file_issues)
        except Exception as exc:
            all_issues.append(
                {
                    "Source_File": fname,
                    "Row_Number": 0,
                    "Column": "FILE",
                    "Rule": "FILE_READ_ERROR",
                    "Details": str(exc),
                }
            )

    consolidated_df, summary_df = consolidate_and_summarize(valid_frames)
    valid_count = len(consolidated_df)
    quarantined_count = max(total_raw_rows - valid_count, 0)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Files Processed", len(inputs))
    m2.metric("Valid Rows", valid_count)
    m3.metric("Excluded / Quarantined", quarantined_count)
    m4.metric("Validation Issues", len(all_issues))

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    consolidated_bytes = build_consolidated_workbook_bytes(consolidated_df, summary_df)
    issues_bytes = build_issues_workbook_bytes(all_issues)

    d1, d2 = st.columns(2)
    with d1:
        st.download_button(
            label="📥 Download Consolidated Report (.xlsx)",
            data=consolidated_bytes,
            file_name=f"consolidated_survey_{timestamp}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            type="primary",
            width="stretch",
        )
    with d2:
        st.download_button(
            label="⚠️ Download Validation Issues (.xlsx)",
            data=issues_bytes,
            file_name=f"validation_issues_{timestamp}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            width="stretch",
        )

    tab_summary, tab_data, tab_issues = st.tabs(
        ["📈 Country Summary & Indicators", "📋 Consolidated Data", "🛠️ Validation Issues"]
    )

    with tab_summary:
        if summary_df.empty:
            st.warning("No valid records available to generate summary indicators.")
        else:
            st.dataframe(summary_df, hide_index=True, width="stretch")
            chart_df = summary_df.copy()
            chart_df["Label"] = chart_df["Country_Code"] + " (" + chart_df["Year"].astype(str) + ")"
            chart_df["Female_Share_Pct"] = pd.to_numeric(
                chart_df["Female_Share_Pct"], errors="coerce"
            ).fillna(0.0)
            st.markdown("#### Female Share (%) by Country & Year")
            chart = (
                alt.Chart(chart_df)
                .mark_bar(color="#1d4ed8", cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
                .encode(
                    x=alt.X("Label:N", sort=None, title="Country & Year"),
                    y=alt.Y(
                        "Female_Share_Pct:Q",
                        scale=alt.Scale(domain=[0, 100]),
                        title="Female Share (%)",
                    ),
                    tooltip=["Country_Code", "Year", "Female_Share_Pct", "Pupil_Teacher_Ratio"],
                )
                .properties(height=320)
            )
            st.altair_chart(chart, use_container_width=True)

    with tab_data:
        if consolidated_df.empty:
            st.warning("No valid rows passed validation.")
        else:
            st.dataframe(consolidated_df, hide_index=True, width="stretch")

    with tab_issues:
        if not all_issues:
            st.success("Zero validation issues found across all submitted files.")
        else:
            st.dataframe(pd.DataFrame(all_issues), hide_index=True, width="stretch")

st.markdown(
    """
    <div class="footer-box">
        Developed by <a href="https://github.com/kmglobal86/kmglobal86.github.io" target="_blank" rel="noopener noreferrer">Kawsar Mia</a> ·
        Business Systems Analyst & Full-Stack Software Engineer ·
        <strong>Solvix Tech Labs</strong> (<code>solvixtechlabs.com</code>)
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown("---")
st.markdown("Developed by [Kawsar Mia](https://kmglobal86.github.io/)")
st.markdown("---")
st.markdown("Developed by [Kawsar Mia](https://kmglobal86.github.io/)")
st.markdown("---")
st.markdown("Developed by [Kawsar Mia](https://kmglobal86.github.io/)")


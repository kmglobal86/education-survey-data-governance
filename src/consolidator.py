import pandas as pd

from src.config import REQUIRED_COLUMNS


def consolidate_and_summarize(
    valid_dfs: list[pd.DataFrame],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    non_empty = [df for df in valid_dfs if df is not None and not df.empty]

    if not non_empty:
        consolidated_df = pd.DataFrame(columns=REQUIRED_COLUMNS)
        summary_cols = [
            "Country_Code",
            "Year",
            "Regions_Count",
            "Total_Schools",
            "Total_Students",
            "Total_Female_Students",
            "Total_Teachers",
            "Female_Share_Pct",
            "Pupil_Teacher_Ratio",
        ]
        return consolidated_df, pd.DataFrame(columns=summary_cols)

    consolidated_df = pd.concat(non_empty, ignore_index=True)
    consolidated_df["Country_Code"] = consolidated_df["Country_Code"].astype(str).str.strip().str.upper()
    consolidated_df["Region"] = consolidated_df["Region"].astype(str).str.strip()
    consolidated_df["Year"] = consolidated_df["Year"].astype(int)

    for col in ["School_Count", "Students_Total", "Female_Students", "Teachers_Total"]:
        consolidated_df[col] = consolidated_df[col].astype(int)

    consolidated_df = consolidated_df.sort_values(
        by=["Country_Code", "Year", "Region"]
    ).reset_index(drop=True)

    summary_df = (
        consolidated_df.groupby(["Country_Code", "Year"], as_index=False)
        .agg(
            Regions_Count=("Region", "nunique"),
            Total_Schools=("School_Count", "sum"),
            Total_Students=("Students_Total", "sum"),
            Total_Female_Students=("Female_Students", "sum"),
            Total_Teachers=("Teachers_Total", "sum"),
        )
        .sort_values(by=["Country_Code", "Year"])
        .reset_index(drop=True)
    )

    summary_df["Female_Share_Pct"] = summary_df.apply(
        lambda r: round((r["Total_Female_Students"] / r["Total_Students"]) * 100, 2)
        if r["Total_Students"] > 0
        else 0.0,
        axis=1,
    )

    summary_df["Pupil_Teacher_Ratio"] = summary_df.apply(
        lambda r: round(r["Total_Students"] / r["Total_Teachers"], 2)
        if r["Total_Teachers"] > 0
        else None,
        axis=1,
    )

    return consolidated_df, summary_df

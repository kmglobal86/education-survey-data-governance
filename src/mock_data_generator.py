from io import BytesIO
from pathlib import Path
import pandas as pd

from src.config import REQUIRED_COLUMNS, TEMPLATE_FILE


def create_template_bytes() -> bytes:
    df = pd.DataFrame(columns=REQUIRED_COLUMNS)
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Survey_Data")
    buffer.seek(0)
    return buffer.getvalue()


def save_template_file(path: Path = TEMPLATE_FILE) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(create_template_bytes())
    return path


def get_demo_submissions() -> dict[str, bytes]:
    samples: dict[str, list[dict[str, object]]] = {
        "submission_bd_2025.xlsx": [
            {
                "Country_Code": "BGD",
                "Year": 2025,
                "Region": "Dhaka",
                "School_Count": 420,
                "Students_Total": 125000,
                "Female_Students": 64000,
                "Teachers_Total": 4100,
            },
            {
                "Country_Code": "BGD",
                "Year": 2025,
                "Region": "Chattogram",
                "School_Count": 310,
                "Students_Total": 89000,
                "Female_Students": 45500,
                "Teachers_Total": 2950,
            },
            {
                "Country_Code": "BGD",
                "Year": 2025,
                "Region": "Sylhet",
                "School_Count": 180,
                "Students_Total": 40000,
                "Female_Students": 42000,
                "Teachers_Total": 1300,
            },
        ],
        "submission_ke_2025.xlsx": [
            {
                "Country_Code": "KEN",
                "Year": 2025,
                "Region": "Nairobi",
                "School_Count": 260,
                "Students_Total": 78000,
                "Female_Students": 39500,
                "Teachers_Total": 2600,
            },
            {
                "Country_Code": "BGD",
                "Year": 2025,
                "Region": "Dhaka",
                "School_Count": 420,
                "Students_Total": 125000,
                "Female_Students": 64000,
                "Teachers_Total": 4100,
            },
        ],
    }

    result: dict[str, bytes] = {}
    for filename, rows in samples.items():
        buf = BytesIO()
        pd.DataFrame(rows, columns=REQUIRED_COLUMNS).to_excel(buf, index=False, engine="openpyxl")
        buf.seek(0)
        result[filename] = buf.getvalue()
    return result

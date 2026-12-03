
import pandas as pd
from pathlib import Path

base = Path(__file__).resolve().parent.parent
df = pd.read_csv(base / "dataset/raw/chicago_311_sample.csv")

summary = {
    "Total Records": len(df),
    "Total Columns": len(df.columns),
    "Missing Values": int(df.isnull().sum().sum()),
    "Duplicate Records": int(df.duplicated().sum()),
    "Unique Request Types": int(df["sr_type"].nunique()),
    "Unique Departments": int(df["owner_department"].nunique())
}

for key, value in summary.items():
    print(f"{key}: {value}")

df.describe(include="all").to_csv(
    base / "dataset/processed/dataset_summary.csv"
)

print("\nSummary saved successfully!")

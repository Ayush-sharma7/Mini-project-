
import pandas as pd
from pathlib import Path

base = Path(__file__).resolve().parent.parent

input_path = base / "dataset" / "raw" / "chicago_311_sample.csv"
output_dir = base / "dataset" / "processed"

output_dir.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(
    input_path,
    dtype={
        "sr_number": "string",
        "zip_code": "string"
    }
)

print("Original dataset shape:", df.shape)

string_columns = [
    "sr_type",
    "owner_department",
    "status",
    "origin",
    "city",
    "zip_code"
]

for column in string_columns:
    df[column] = df[column].str.strip()

df["created_date"] = pd.to_datetime(
    df["created_date"],
    errors="coerce",
    utc=True
)

df["closed_date"] = pd.to_datetime(
    df["closed_date"],
    errors="coerce",
    utc=True
)

numeric_columns = [
    "ward",
    "community_area",
    "latitude",
    "longitude"
]

for column in numeric_columns:
    df[column] = pd.to_numeric(
        df[column],
        errors="coerce"
    )

df = df.drop_duplicates(subset=["sr_number"])

df = df.dropna(
    subset=["sr_type", "owner_department"]
)

df["created_month"] = df["created_date"].dt.month
df["created_day_of_week"] = df["created_date"].dt.dayofweek
df["created_hour"] = df["created_date"].dt.hour

cleaned_path = output_dir / "chicago_311_cleaned.csv"
mapping_path = output_dir / "service_department_mapping.csv"

df.to_csv(cleaned_path, index=False)

mapping = (
    df[["sr_type", "owner_department"]]
    .drop_duplicates()
    .sort_values("sr_type")
)

mapping.to_csv(mapping_path, index=False)

print("\n========== PREPROCESSING REPORT ==========")
print("Cleaned dataset shape:", df.shape)
print("Missing values after cleaning:")
print(df.isnull().sum())

print("\nUnique service types:", df["sr_type"].nunique())
print("Unique departments:", df["owner_department"].nunique())

print("\nService-to-department mapping:")
print(mapping.head(15))

print("\nSaved files:")
print(cleaned_path)
print(mapping_path)

print("\nPreprocessing completed successfully!")

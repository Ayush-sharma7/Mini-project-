
import pandas as pd
from pathlib import Path

base = Path(__file__).resolve().parent.parent

file_path = base / "dataset" / "raw" / "chicago_311_sample.csv"

df = pd.read_csv(file_path)

print("\n========== 1. SERVICE TYPE VS DEPARTMENT ==========")

mapping = df.groupby("sr_type")["owner_department"].nunique()

print("Total service types:", len(mapping))
print("Types mapped to multiple departments:", (mapping > 1).sum())
print("\nService types with multiple departments:")
print(mapping[mapping > 1])

print("\n========== 2. OPEN STATUS VS CLOSED DATE ==========")

df["closed_missing"] = df["closed_date"].isna()

print(pd.crosstab(
    df["status"],
    df["closed_missing"],
    margins=True
))

print("\n========== 3. DUPLICATE COMPLAINT IDS ==========")

print("Duplicate IDs:", df["sr_number"].duplicated().sum())

print("\n========== 4. DEPARTMENT CLASS DISTRIBUTION ==========")

department_counts = df["owner_department"].value_counts()

print(department_counts)

print("\nDepartments with fewer than 50 records:")
print(department_counts[department_counts < 50])

print("\n========== 5. DATE RANGE ==========")

df["created_date"] = pd.to_datetime(
    df["created_date"],
    errors="coerce"
)

print("Earliest:", df["created_date"].min())
print("Latest:", df["created_date"].max())

print("\n========== 6. LOCATION VALIDATION ==========")

print("Missing latitude:", df["latitude"].isna().sum())
print("Missing longitude:", df["longitude"].isna().sum())
print("Missing ward:", df["ward"].isna().sum())

print("\n========== VALIDATION COMPLETED ==========")

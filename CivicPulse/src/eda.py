
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

base = Path(__file__).resolve().parent.parent

file_path = base / "dataset" / "raw" / "chicago_311_sample.csv"

output_dir = base / "dataset" / "processed"
output_dir.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(file_path)

print("\n========== 1. DATASET OVERVIEW ==========")
print("Total records:", len(df))
print("Total columns:", len(df.columns))
print("Memory usage:", round(df.memory_usage(deep=True).sum() / 1024**2, 2), "MB")

print("\n========== 2. MISSING VALUES ==========")
missing = df.isnull().sum()
missing_percentage = (missing / len(df)) * 100

missing_report = pd.DataFrame({
    "Missing Values": missing,
    "Missing Percentage": missing_percentage.round(2)
})

print(missing_report.sort_values("Missing Percentage", ascending=False))

missing_report.to_csv(output_dir / "missing_values.csv")

print("\n========== 3. DUPLICATE RECORDS ==========")
print("Duplicate rows:", df.duplicated().sum())
print("Duplicate complaint IDs:", df["sr_number"].duplicated().sum())

print("\n========== 4. SERVICE REQUEST TYPES ==========")
print(df["sr_type"].value_counts().head(15))

print("\n========== 5. DEPARTMENT DISTRIBUTION ==========")
print(df["owner_department"].value_counts(dropna=False).head(15))

print("\n========== 6. STATUS DISTRIBUTION ==========")
print(df["status"].value_counts(dropna=False))

print("\n========== 7. COMPLAINT ORIGIN ==========")
print(df["origin"].value_counts(dropna=False))

print("\n========== 8. DATE ANALYSIS ==========")
df["created_date"] = pd.to_datetime(
    df["created_date"], errors="coerce"
)

print("Earliest date:", df["created_date"].min())
print("Latest date:", df["created_date"].max())

print("\n========== 9. LOCATION ANALYSIS ==========")
print("Missing latitude:", df["latitude"].isnull().sum())
print("Missing longitude:", df["longitude"].isnull().sum())
print("Unique wards:", df["ward"].nunique())
print("Unique ZIP codes:", df["zip_code"].nunique())

print("\nGenerating visualizations...")

# Chart 1: Top service request types
plt.figure(figsize=(12, 7))

df["sr_type"].value_counts().head(10).sort_values().plot(
    kind="barh"
)

plt.title("Top 10 Service Request Types")
plt.xlabel("Number of Requests")
plt.ylabel("Request Type")
plt.tight_layout()
plt.savefig(output_dir / "top_request_types.png")
plt.close()

# Chart 2: Department distribution
plt.figure(figsize=(12, 7))

df["owner_department"].fillna("Unknown").value_counts().head(10).sort_values().plot(
    kind="barh"
)

plt.title("Top 10 Responsible Departments")
plt.xlabel("Number of Requests")
plt.ylabel("Department")
plt.tight_layout()
plt.savefig(output_dir / "department_distribution.png")
plt.close()

# Chart 3: Status distribution
plt.figure(figsize=(9, 6))

df["status"].fillna("Unknown").value_counts().plot(
    kind="bar"
)

plt.title("Service Request Status Distribution")
plt.xlabel("Status")
plt.ylabel("Number of Requests")
plt.xticks(rotation=30)
plt.tight_layout()
plt.savefig(output_dir / "status_distribution.png")
plt.close()

print("\nEDA completed successfully!")
print("Reports and graphs saved in dataset/processed/")

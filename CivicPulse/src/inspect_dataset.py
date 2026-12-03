
import pandas as pd
from pathlib import Path
import matplotlib.pyplot as plt

file_path = Path(__file__).resolve().parent.parent / "dataset" / "raw" / "chicago_311_sample.csv"

df = pd.read_csv(file_path)

print("\n========== DATASET SHAPE ==========")
print(df.shape)

print("\n========== FIRST 5 RECORDS ==========")
print(df.head())

print("\n========== COLUMN NAMES ==========")
print(df.columns.tolist())

print("\n========== DATASET INFORMATION ==========")
df.info()

print("\n========== MISSING VALUES ==========")
print(df.isnull().sum())

print("\n========== UNIQUE VALUES ==========")
print(df.nunique())

print("\n========== TOP 15 COMPLAINT TYPES ==========")
print(df["sr_type"].value_counts().head(15))

print("\n========== DEPARTMENT DISTRIBUTION ==========")
print(df["owner_department"].value_counts().head(15))



top_types = df["sr_type"].value_counts().head(10)

plt.figure(figsize=(12, 6))
top_types.sort_values().plot(kind="barh")

plt.title("Top 10 Chicago 311 Service Request Types")
plt.xlabel("Number of Requests")
plt.ylabel("Request Type")

plt.tight_layout()
plt.show()


print("\n========== ALL COLUMN NAMES ==========")
for i, column in enumerate(df.columns, start=1):
    print(i, column)

print("\n========== SAMPLE DATA ==========")
print(df.head(3).to_string())

print("\n========== FILE SIZE ==========")
print(f"{file_path.stat().st_size / (1024 * 1024):.2f} MB")
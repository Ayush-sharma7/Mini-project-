
from datasets import load_dataset
from pathlib import Path
import pandas as pd

print("Downloading CivicDex NLP dataset...")

dataset = load_dataset("JadeSamLee/civicdex")

df = dataset["train"].to_pandas()

base = Path(__file__).resolve().parent.parent
output_dir = base / "dataset" / "raw"
output_dir.mkdir(parents=True, exist_ok=True)

output_path = output_dir / "civic_complaints_raw.csv"
df.to_csv(output_path, index=False, encoding="utf-8-sig")

print("\nDownload completed!")
print("Dataset shape:", df.shape)

print("\nColumns:")
print(df.columns.tolist())

print("\nFirst 10 records:")
print(df.head(10).to_string())

print("\nDepartment distribution:")
print(df["department"].value_counts(dropna=False))

print("\nUrgency distribution:")
print(df["urgency"].value_counts(dropna=False))

print("\nLanguage distribution:")
print(df["language_type"].value_counts(dropna=False))

print("\nData source distribution:")
print(df["source_type"].value_counts(dropna=False))

print("\nMissing values:")
print(df.isnull().sum())

print("\nSaved to:", output_path)

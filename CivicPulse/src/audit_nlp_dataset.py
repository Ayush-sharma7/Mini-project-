
import pandas as pd
from pathlib import Path

base = Path(__file__).resolve().parent.parent

file_path = base / "dataset" / "raw" / "civic_complaints_raw.csv"

df = pd.read_csv(file_path)

print("\n========== 1. DATASET OVERVIEW ==========")
print("Shape:", df.shape)
print("Unique request IDs:", df["request_id"].nunique())

print("\n========== 2. EXISTING SPLITS ==========")
print(df["split"].value_counts(dropna=False))

print("\nSource type vs split:")
print(pd.crosstab(df["source_type"], df["split"]))

print("\n========== 3. DUPLICATE TEXT ==========")
print("Duplicate raw text:", df["raw_text"].duplicated().sum())
print("Duplicate normalized text:", df["normalized_text"].duplicated().sum())
print("Duplicate English gloss:", df["english_gloss"].duplicated().sum())

print("\n========== 4. LABEL DISTRIBUTION BY SOURCE ==========")
print("\nDepartment by source:")
print(pd.crosstab(df["department"], df["source_type"]))

print("\nUrgency by source:")
print(pd.crosstab(df["urgency"], df["source_type"]))

print("\n========== 5. LABEL DISTRIBUTION BY SPLIT ==========")
print("\nDepartment by split:")
print(pd.crosstab(df["department"], df["split"]))

print("\nUrgency by split:")
print(pd.crosstab(df["urgency"], df["split"]))

print("\n========== 6. CRITICAL LABEL CHECK ==========")
print("Critical examples:", (df["urgency"].str.lower() == "critical").sum())

print("\n========== 7. DUPLICATE TEXT WITH DIFFERENT LABELS ==========")
duplicates = df[
    df.duplicated("normalized_text", keep=False)
].sort_values("normalized_text")

if len(duplicates):
    print(
        duplicates[
            ["normalized_text", "department", "urgency", "source_type", "split"]
        ].head(30).to_string(index=False)
    )
else:
    print("No duplicate normalized text found.")

print("\n========== 8. LANGUAGE AND SOURCE ==========")
print(pd.crosstab(df["language_type"], df["source_type"]))

print("\n========== AUDIT COMPLETED ==========")


import pandas as pd
from pathlib import Path

base = Path(__file__).resolve().parent.parent
file_path = base / "dataset" / "raw" / "civic_complaints_raw.csv"

df = pd.read_csv(file_path)

print("\n========== 1. DUPLICATE REQUEST IDs ==========")

id_counts = df["request_id"].value_counts()
duplicate_ids = id_counts[id_counts > 1]

print("Unique IDs:", df["request_id"].nunique())
print("IDs appearing multiple times:", len(duplicate_ids))
print("Rows belonging to repeated IDs:", duplicate_ids.sum())

print("\nSample repeated IDs:")
if len(duplicate_ids):
    sample_ids = duplicate_ids.head(10).index
    print(
        df[df["request_id"].isin(sample_ids)][
            ["request_id", "raw_text", "department", "urgency",
             "source_type", "split"]
        ].to_string(index=False)
    )

print("\n========== 2. EXACT DUPLICATE ROWS ==========")

print("Exact duplicate rows:", df.duplicated().sum())

print("\n========== 3. DUPLICATES ACROSS SPLITS ==========")

text_splits = df.groupby("normalized_text")["split"].nunique()

cross_split_texts = text_splits[text_splits > 1]

print("Texts appearing in multiple splits:", len(cross_split_texts))

if len(cross_split_texts):
    print(
        df[df["normalized_text"].isin(cross_split_texts.index)][
            ["normalized_text", "department", "urgency", "split"]
        ].sort_values("normalized_text").head(30).to_string(index=False)
    )

print("\n========== 4. TEXT WITH CONFLICTING LABELS ==========")

label_counts = df.groupby("normalized_text").agg(
    department_count=("department", "nunique"),
    urgency_count=("urgency", "nunique")
)

conflicts = label_counts[
    (label_counts["department_count"] > 1) |
    (label_counts["urgency_count"] > 1)
]

print("Texts with conflicting labels:", len(conflicts))

if len(conflicts):
    print(
        df[df["normalized_text"].isin(conflicts.index)][
            ["normalized_text", "department", "urgency",
             "source_type", "split"]
        ].sort_values("normalized_text").head(50).to_string(index=False)
    )

print("\n========== 5. REPEATED TEXT GROUP SUMMARY ==========")

repeated = df[df.duplicated("normalized_text", keep=False)]

print("Rows in repeated text groups:", len(repeated))
print("Number of repeated text groups:",
      repeated["normalized_text"].nunique())

print("\n========== AUDIT COMPLETED ==========")

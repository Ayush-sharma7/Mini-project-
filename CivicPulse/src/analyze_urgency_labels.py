
import pandas as pd
from pathlib import Path

base = Path(__file__).resolve().parent.parent

data_path = base / "dataset" / "processed" / "civic_urgency_dataset.csv"

df = pd.read_csv(data_path)

print("Total records:", len(df))

print("\n========== URGENCY DISTRIBUTION ==========")
print(df["urgency"].value_counts())

print("\n========== URGENCY BY SOURCE ==========")
print(pd.crosstab(df["source_type"], df["urgency"]))

print("\n========== URGENCY BY DEPARTMENT ==========")
print(pd.crosstab(df["department"], df["urgency"]))

print("\n========== SIMILAR COMPLAINTS ==========")

for department in sorted(df["department"].unique()):
    subset = df[df["department"] == department]

    print(f"\nDepartment: {department}")

    for urgency in ["low", "medium", "high"]:
        examples = subset[
            subset["urgency"] == urgency
        ]["english_gloss"].head(5).tolist()

        print(f"\n{urgency.upper()} examples:")

        for example in examples:
            print("-", example)

print("\n========== SOURCE-WISE URGENCY PROPORTIONS ==========")
print(
    pd.crosstab(
        df["source_type"],
        df["urgency"],
        normalize="index"
    ).round(3)
)

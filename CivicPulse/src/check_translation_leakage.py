
import pandas as pd
from pathlib import Path

base = Path(__file__).resolve().parent.parent

files = [
    "civic_department_dataset.csv",
    "civic_urgency_dataset.csv"
]

for filename in files:
    path = base / "dataset" / "processed" / filename
    df = pd.read_csv(path)

    print(f"\n========== {filename} ==========")

    for column in ["english_gloss", "raw_text"]:
        split_counts = df.groupby(column)["split"].nunique()
        leaked = split_counts[split_counts > 1]

        print(f"\n{column} leakage:", len(leaked))

        if len(leaked):
            print("Examples:")
            print(leaked.head(10))
    
    print("\nSource distribution by split:")
    print(pd.crosstab(df["source_type"], df["split"]))

print("\nTranslation leakage check completed!")

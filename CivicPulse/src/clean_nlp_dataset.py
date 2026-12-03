
import pandas as pd
from pathlib import Path
from sklearn.model_selection import train_test_split

base = Path(__file__).resolve().parent.parent

input_path = base / "dataset" / "raw" / "civic_complaints_raw.csv"
output_dir = base / "dataset" / "processed"
output_dir.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(input_path)

print("Original dataset:", df.shape)

# Step 1: Remove exact duplicate rows
df = df.drop_duplicates().copy()

print("After removing exact duplicates:", df.shape)

# Step 2: Identify texts with conflicting labels
label_summary = df.groupby("normalized_text").agg(
    department_count=("department", "nunique"),
    urgency_count=("urgency", "nunique")
)

department_conflicts = label_summary[
    label_summary["department_count"] > 1
].index

urgency_conflicts = label_summary[
    label_summary["urgency_count"] > 1
].index

print("\nDepartment-conflicting texts:", len(department_conflicts))
print("Urgency-conflicting texts:", len(urgency_conflicts))

# Step 3: Create department dataset
department_df = df[
    ~df["normalized_text"].isin(department_conflicts)
].copy()

# One example per normalized complaint
department_df = department_df.drop_duplicates(
    subset=["normalized_text"]
).copy()

# Step 4: Create urgency dataset
urgency_df = df[
    ~df["normalized_text"].isin(urgency_conflicts)
].copy()

urgency_df = urgency_df.drop_duplicates(
    subset=["normalized_text"]
).copy()

# Step 5: Create fresh stratified splits
def create_splits(data, target):
    train, temporary = train_test_split(
        data,
        test_size=0.30,
        random_state=42,
        stratify=data[target]
    )

    validation, test = train_test_split(
        temporary,
        test_size=0.50,
        random_state=42,
        stratify=temporary[target]
    )

    train = train.copy()
    validation = validation.copy()
    test = test.copy()

    train["split"] = "train"
    validation["split"] = "val"
    test["split"] = "test"

    result = pd.concat(
        [train, validation, test],
        ignore_index=True
    )

    return result.sample(frac=1, random_state=42).reset_index(drop=True)


department_df = create_splits(
    department_df, "department"
)

urgency_df = create_splits(
    urgency_df, "urgency"
)

# Step 6: Save both datasets
department_path = output_dir / "civic_department_dataset.csv"
urgency_path = output_dir / "civic_urgency_dataset.csv"

department_df.to_csv(
    department_path, index=False, encoding="utf-8-sig"
)

urgency_df.to_csv(
    urgency_path, index=False, encoding="utf-8-sig"
)

# Step 7: Print reports
print("\n========== DEPARTMENT DATASET ==========")
print("Shape:", department_df.shape)
print("\nDepartment distribution:")
print(department_df["department"].value_counts())
print("\nSplit distribution:")
print(department_df["split"].value_counts())
print("\nDepartment by split:")
print(pd.crosstab(
    department_df["department"],
    department_df["split"]
))

print("\n========== URGENCY DATASET ==========")
print("Shape:", urgency_df.shape)
print("\nUrgency distribution:")
print(urgency_df["urgency"].value_counts())
print("\nSplit distribution:")
print(urgency_df["split"].value_counts())
print("\nUrgency by split:")
print(pd.crosstab(
    urgency_df["urgency"],
    urgency_df["split"]
))

# Step 8: Verify no text leakage
for name, dataset in [
    ("Department", department_df),
    ("Urgency", urgency_df)
]:
    split_sets = {
        split: set(
            dataset.loc[
                dataset["split"] == split,
                "normalized_text"
            ]
        )
        for split in ["train", "val", "test"]
    }

    train_val = split_sets["train"] & split_sets["val"]
    train_test = split_sets["train"] & split_sets["test"]
    val_test = split_sets["val"] & split_sets["test"]

    print(f"\n{name} text leakage check:")
    print("Train vs validation:", len(train_val))
    print("Train vs test:", len(train_test))
    print("Validation vs test:", len(val_test))

print("\nSaved files:")
print(department_path)
print(urgency_path)

print("\nNLP dataset cleaning completed!")

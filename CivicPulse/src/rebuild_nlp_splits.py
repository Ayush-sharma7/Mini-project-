
import pandas as pd
from pathlib import Path
from sklearn.model_selection import GroupShuffleSplit

base = Path(__file__).resolve().parent.parent

input_path = base / "dataset" / "raw" / "civic_complaints_raw.csv"
output_dir = base / "dataset" / "processed"
output_dir.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(input_path)
df = df.drop_duplicates().reset_index(drop=True)

print("Dataset after exact duplicate removal:", df.shape)

# Create connected groups using raw text and English translations
parent = list(range(len(df)))

def find(x):
    if parent[x] != x:
        parent[x] = find(parent[x])
    return parent[x]

def union(a, b):
    root_a = find(a)
    root_b = find(b)

    if root_a != root_b:
        parent[root_b] = root_a

seen = {}

for column in ["raw_text", "english_gloss"]:
    for index, value in enumerate(df[column].fillna("").astype(str)):
        value = value.strip()

        if not value:
            continue

        key = (column, value)

        if key in seen:
            union(index, seen[key])
        else:
            seen[key] = index

df["_group_id"] = [find(i) for i in range(len(df))]

print("Connected complaint groups:", df["_group_id"].nunique())

# Split records by connected group, never by individual row
def prepare_dataset(target, filename):
    data = df.copy()

    print(f"\n========== {target.upper()} DATASET ==========")

    # Exclude groups with conflicting target labels
    label_counts = data.groupby("_group_id")[target].nunique()

    conflicting_groups = label_counts[
        label_counts > 1
    ].index

    print("Groups with conflicting labels:", len(conflicting_groups))

    data = data[
        ~data["_group_id"].isin(conflicting_groups)
    ].copy()

    # One example per English translation
    data = data.drop_duplicates(
        subset=["english_gloss"]
    ).copy()

    print("Records after cleaning:", len(data))
    print("Unique English translations:",
          data["english_gloss"].nunique())

    # First split: 70% train, 30% temporary
    first_split = GroupShuffleSplit(
        n_splits=1,
        test_size=0.30,
        random_state=42
    )

    train_indices, temp_indices = next(
        first_split.split(
            data,
            groups=data["_group_id"]
        )
    )

    train = data.iloc[train_indices].copy()
    temporary = data.iloc[temp_indices].copy()

    # Second split: divide temporary data equally
    second_split = GroupShuffleSplit(
        n_splits=1,
        test_size=0.50,
        random_state=42
    )

    val_indices, test_indices = next(
        second_split.split(
            temporary,
            groups=temporary["_group_id"]
        )
    )

    validation = temporary.iloc[val_indices].copy()
    test = temporary.iloc[test_indices].copy()

    train["split"] = "train"
    validation["split"] = "val"
    test["split"] = "test"

    result = pd.concat(
        [train, validation, test],
        ignore_index=True
    )

    # Remove internal grouping column
    result = result.drop(columns=["_group_id"])

    print("\nDataset shape:", result.shape)

    print("\nTarget distribution:")
    print(result[target].value_counts())

    print("\nTarget by split:")
    print(pd.crosstab(result[target], result["split"]))

    print("\nSource by split:")
    print(pd.crosstab(result["source_type"], result["split"]))

    # Verify leakage for both text columns
    for column in ["raw_text", "english_gloss"]:
        split_sets = {
            split: set(
                result.loc[
                    result["split"] == split, column
                ].dropna()
            )
            for split in ["train", "val", "test"]
        }

        print(f"\n{column} leakage:")

        print(
            "Train vs validation:",
            len(split_sets["train"] & split_sets["val"])
        )

        print(
            "Train vs test:",
            len(split_sets["train"] & split_sets["test"])
        )

        print(
            "Validation vs test:",
            len(split_sets["val"] & split_sets["test"])
        )

    output_path = output_dir / filename

    result.to_csv(
        output_path,
        index=False,
        encoding="utf-8-sig"
    )

    print("\nSaved:", output_path)

    return result


department_df = prepare_dataset(
    "department",
    "civic_department_dataset.csv"
)

urgency_df = prepare_dataset(
    "urgency",
    "civic_urgency_dataset.csv"
)

print("\n========== REBUILD COMPLETED ==========")

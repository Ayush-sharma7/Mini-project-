
import pandas as pd
import joblib

from pathlib import Path
from sklearn.metrics import classification_report

base = Path(__file__).resolve().parent.parent

data_path = base / "dataset" / "processed" / "civic_urgency_dataset.csv"
model_path = base / "models" / "urgency_model.pkl"
output_path = base / "dataset" / "processed" / "urgency_errors.csv"

df = pd.read_csv(data_path)
test = df[df["split"] == "test"].copy()

model = joblib.load(model_path)

test["predicted_urgency"] = model.predict(
    test["english_gloss"].fillna("")
)

test["correct"] = (
    test["urgency"] == test["predicted_urgency"]
)

errors = test[~test["correct"]].copy()

print("Total test complaints:", len(test))
print("Correct predictions:", test["correct"].sum())
print("Incorrect predictions:", len(errors))

print("\nError distribution:")
print(
    errors.groupby(
        ["urgency", "predicted_urgency"]
    ).size().sort_values(ascending=False)
)

print("\nIncorrectly classified complaints:")

for _, row in errors.iterrows():
    print("\nComplaint:", row["english_gloss"])
    print("Actual urgency:", row["urgency"])
    print("Predicted urgency:", row["predicted_urgency"])
    print("Department:", row["department"])
    print("Source:", row["source_type"])
    print("-" * 70)

errors.to_csv(output_path, index=False, encoding="utf-8-sig")

print("\nSaved error analysis to:", output_path)

print("\nClassification report:")
print(
    classification_report(
        test["urgency"],
        test["predicted_urgency"],
        zero_division=0
    )
)


import pandas as pd
import joblib

from pathlib import Path
from sklearn.pipeline import Pipeline, FeatureUnion
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    classification_report,
    confusion_matrix
)

base = Path(__file__).resolve().parent.parent

data_path = base / "dataset" / "processed" / "civic_urgency_dataset.csv"
model_path = base / "models" / "urgency_model_best.pkl"
report_path = base / "dataset" / "processed" / "urgency_final_report.txt"

df = pd.read_csv(data_path)

train = df[df["split"] == "train"]
validation = df[df["split"] == "val"]
test = df[df["split"] == "test"]

X_train = train["english_gloss"].fillna("")
y_train = train["urgency"]

X_val = validation["english_gloss"].fillna("")
y_val = validation["urgency"]

X_test = test["english_gloss"].fillna("")
y_test = test["urgency"]

model = Pipeline([
    ("features", FeatureUnion([
        ("word", TfidfVectorizer(
            analyzer="word",
            ngram_range=(1, 2),
            max_features=10000,
            sublinear_tf=True
        )),
        ("character", TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=(2, 5),
            max_features=10000,
            sublinear_tf=True
        ))
    ])),
    ("classifier", LogisticRegression(
        max_iter=2000,
        class_weight="balanced",
        random_state=42
    ))
])

print("Training best urgency classifier...")

model.fit(X_train, y_train)

val_predictions = model.predict(X_val)
test_predictions = model.predict(X_test)

val_accuracy = accuracy_score(y_val, val_predictions)
val_f1 = f1_score(y_val, val_predictions, average="macro")

test_accuracy = accuracy_score(y_test, test_predictions)
test_f1 = f1_score(y_test, test_predictions, average="macro")

val_report = classification_report(
    y_val,
    val_predictions,
    zero_division=0
)

test_report = classification_report(
    y_test,
    test_predictions,
    zero_division=0
)

labels = model.classes_

val_matrix = confusion_matrix(
    y_val,
    val_predictions,
    labels=labels
)

test_matrix = confusion_matrix(
    y_test,
    test_predictions,
    labels=labels
)

print("\n========== VALIDATION RESULTS ==========")
print("Accuracy:", val_accuracy)
print("Macro F1:", val_f1)
print(val_report)
print("Confusion Matrix:")
print(val_matrix)

print("\n========== FINAL TEST RESULTS ==========")
print("Accuracy:", test_accuracy)
print("Macro F1:", test_f1)
print(test_report)
print("Confusion Matrix:")
print(test_matrix)

model_path.parent.mkdir(parents=True, exist_ok=True)
joblib.dump(model, model_path)

with open(report_path, "w", encoding="utf-8") as file:
    file.write("VALIDATION RESULTS\n")
    file.write(f"Accuracy: {val_accuracy}\n")
    file.write(f"Macro F1: {val_f1}\n")
    file.write(val_report)
    file.write(f"\nConfusion Matrix:\n{val_matrix}\n")

    file.write("\nFINAL TEST RESULTS\n")
    file.write(f"Accuracy: {test_accuracy}\n")
    file.write(f"Macro F1: {test_f1}\n")
    file.write(test_report)
    file.write(f"\nConfusion Matrix:\n{test_matrix}\n")

print("\nModel saved:", model_path)
print("Report saved:", report_path)

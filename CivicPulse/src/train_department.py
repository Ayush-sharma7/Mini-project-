
import pandas as pd
import joblib

from pathlib import Path
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

base = Path(__file__).resolve().parent.parent

data_path = base / "dataset" / "processed" / "civic_department_dataset.csv"
model_path = base / "models" / "department_model.pkl"

df = pd.read_csv(data_path)

train = df[df["split"] == "train"]
validation = df[df["split"] == "val"]
test = df[df["split"] == "test"]

X_train = train["english_gloss"].fillna("")
y_train = train["department"]

X_val = validation["english_gloss"].fillna("")
y_val = validation["department"]

X_test = test["english_gloss"].fillna("")
y_test = test["department"]

model = Pipeline([
    ("tfidf", TfidfVectorizer(
        lowercase=True,
        ngram_range=(1, 2),
        max_features=10000,
        sublinear_tf=True
    )),
    ("classifier", LogisticRegression(
        max_iter=2000,
        class_weight="balanced",
        random_state=42
    ))
])

print("Training department classifier...")

model.fit(X_train, y_train)

val_predictions = model.predict(X_val)

print("\n========== VALIDATION RESULTS ==========")
print("Accuracy:", accuracy_score(y_val, val_predictions))
print("\nClassification Report:")
print(classification_report(y_val, val_predictions, zero_division=0))

print("\nConfusion Matrix:")
print(confusion_matrix(y_val, val_predictions, labels=model.classes_))
print("\nClass Labels:")
print(model.classes_)

test_predictions = model.predict(X_test)

print("\n========== TEST RESULTS ==========")
print("Accuracy:", accuracy_score(y_test, test_predictions))
print("\nClassification Report:")
print(classification_report(y_test, test_predictions, zero_division=0))

print("\nConfusion Matrix:")
print(confusion_matrix(y_test, test_predictions, labels=model.classes_))
print("\nClass Labels:")
print(model.classes_)

model_path.parent.mkdir(parents=True, exist_ok=True)
joblib.dump(model, model_path)

print("\nModel saved to:", model_path)

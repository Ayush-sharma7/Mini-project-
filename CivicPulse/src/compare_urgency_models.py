
import pandas as pd
import joblib

from pathlib import Path
from sklearn.pipeline import Pipeline, FeatureUnion
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.metrics import accuracy_score, f1_score, classification_report

base = Path(__file__).resolve().parent.parent

data_path = base / "dataset" / "processed" / "civic_urgency_dataset.csv"

df = pd.read_csv(data_path)

train = df[df["split"] == "train"]
validation = df[df["split"] == "val"]

X_train = train["english_gloss"].fillna("")
y_train = train["urgency"]

X_val = validation["english_gloss"].fillna("")
y_val = validation["urgency"]
print("\nTraining Dataset Distribution:")
print(y_train.value_counts())

print("\nValidation Dataset Distribution:")
print(y_val.value_counts())

models = {
    "TF-IDF Logistic Regression": Pipeline([
        ("tfidf", TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=10000,
            sublinear_tf=True
        )),
        ("classifier", LogisticRegression(
            max_iter=2000,
            class_weight="balanced",
            random_state=42
        ))
    ]),

    "TF-IDF Linear SVM": Pipeline([
        ("tfidf", TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=10000,
            sublinear_tf=True
        )),
        ("classifier", LinearSVC(
            class_weight="balanced",
            random_state=42
        ))
    ]),

    "Word + Character TF-IDF": Pipeline([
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
}

results = []

print("Comparing urgency models...")

for name, model in models.items():
    print(f"\nTraining: {name}")

    model.fit(X_train, y_train)

    predictions = model.predict(X_val)

    accuracy = accuracy_score(y_val, predictions)
    macro_f1 = f1_score(
        y_val,
        predictions,
        average="macro"
    )

    results.append({
        "Model": name,
        "Accuracy": accuracy,
        "Macro F1": macro_f1
    })

    print("Accuracy:", accuracy)
    print("Macro F1:", macro_f1)

    print("\nClassification Report:")
    print(classification_report(
        y_val,
        predictions,
        zero_division=0
    ))

results_df = pd.DataFrame(results)

print("\n========== MODEL COMPARISON ==========")
print(results_df.to_string(index=False))

results_path = base / "dataset" / "processed" / "urgency_model_comparison.csv"

results_df.to_csv(results_path, index=False)

print("\nResults saved to:", results_path)


import pandas as pd
from pathlib import Path
from scipy.stats import chi2_contingency
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import cross_val_score, StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression

base = Path(__file__).resolve().parent.parent

data_path = base / "dataset" / "processed" / "civic_urgency_dataset.csv"

df = pd.read_csv(data_path)

print("========== DEPARTMENT AND URGENCY ASSOCIATION ==========")

table = pd.crosstab(df["department"], df["urgency"])

chi2, p_value, dof, expected = chi2_contingency(table)

n = table.to_numpy().sum()
cramers_v = (chi2 / (n * min(table.shape[0] - 1, table.shape[1] - 1))) ** 0.5

print("Chi-square:", chi2)
print("P-value:", p_value)
print("Degrees of freedom:", dof)
print("Cramer's V:", cramers_v)

print("\n========== URGENCY BASELINE ==========")

X = df["english_gloss"].fillna("")
y = df["urgency"]

model = Pipeline([
    ("tfidf", TfidfVectorizer(
        lowercase=True,
        ngram_range=(1, 2),
        max_features=10000
    )),
    ("classifier", LogisticRegression(
        max_iter=2000,
        class_weight="balanced",
        random_state=42
    ))
])

cv = StratifiedKFold(
    n_splits=5,
    shuffle=True,
    random_state=42
)

scores = cross_val_score(
    model,
    X,
    y,
    cv=cv,
    scoring="f1_macro"
)

print("5-Fold Macro F1 scores:", scores)
print("Mean Macro F1:", scores.mean())
print("Standard Deviation:", scores.std())

print("\n========== DEPARTMENT-ONLY BASELINE ==========")

department_model = LogisticRegression(
    max_iter=2000,
    class_weight="balanced",
    random_state=42
)

department_codes = df["department"].astype("category").cat.codes.values.reshape(-1, 1)

from sklearn.model_selection import cross_val_score

department_scores = cross_val_score(
    department_model,
    department_codes,
    y,
    cv=cv,
    scoring="f1_macro"
)

print("Department-only Macro F1 scores:", department_scores)
print("Department-only Mean Macro F1:", department_scores.mean())

"""Complaint classification, safety-hazard detection, and prediction service."""

from functools import lru_cache
from pathlib import Path
import joblib

try:
    from src.location_extractor import extract_location
except ImportError:
    from location_extractor import extract_location

BASE_DIR = Path(__file__).resolve().parent.parent

SAFETY_PHRASES = [
    "hanging electric wire",
    "dangerous electric wire",
    "exposed electric wire",
    "exposed live wire",
    "exposed electrical wire",
    "live electric wire",
    "live wire",
    "electric wire sparking",
    "sparking electric line",
    "sparking transformer",
    "transformer explosion",
    "short circuit",
    "electric shock",
    "electric pole falling",
    "fallen electric pole",
    "gas leak",
    "broken gas pipe",
    "fire spreading",
    "building collapse",
    "collapsed wall",
    "open manhole",
    "uncovered manhole",
    "sewage overflowing into homes",
]

SUPPORTED_URGENCIES = ("low", "medium", "high", "critical")
SUPPORTED_STATUSES = ("Pending human review", "Approved", "In Progress", "Resolved")

DEPARTMENT_LOW_CONFIDENCE_THRESHOLD = 0.5
URGENCY_LOW_CONFIDENCE_THRESHOLD = 0.55


@lru_cache(maxsize=1)
def load_models():
    """Load and cache trained department and urgency scikit-learn pipelines."""
    department_model = joblib.load(BASE_DIR / "models" / "department_model.pkl")
    urgency_model = joblib.load(BASE_DIR / "models" / "urgency_model.pkl")
    return department_model, urgency_model


def get_supported_departments() -> list[str]:
    """Return sorted department class names supported by the trained model."""
    department_model, _ = load_models()
    return sorted(str(label) for label in department_model.classes_)


def get_top_predictions(model, complaint: str, count: int = 3) -> list[dict]:
    """Return top-k class labels and confidence scores for a single complaint."""
    probabilities = model.predict_proba([complaint])[0]
    classes = model.classes_

    results = sorted(
        zip(classes, probabilities),
        key=lambda item: item[1],
        reverse=True,
    )

    return [
        {
            "label": str(label),
            "score": round(float(score), 4),
        }
        for label, score in results[:count]
    ]


def detect_safety_hazard(complaint: str) -> list[str]:
    """Detect safety-critical phrases inside complaint text (longest phrases first)."""
    text = complaint.lower()
    matched: list[str] = []
    for phrase in sorted(SAFETY_PHRASES, key=len, reverse=True):
        if phrase in text and not any(phrase in existing for existing in matched):
            matched.append(phrase)
    return matched


def predict_complaint(complaint: str) -> dict:
    """Classify department & urgency, detect safety hazards, and extract locations."""
    if not isinstance(complaint, str):
        raise ValueError("Complaint must be a text string.")

    cleaned_complaint = complaint.strip()

    if not cleaned_complaint:
        raise ValueError("Complaint cannot be empty.")
    if len(cleaned_complaint) < 5:
        raise ValueError("Complaint must be at least 5 characters long.")
    if len(cleaned_complaint) > 2000:
        raise ValueError("Complaint cannot exceed 2000 characters.")

    department_model, urgency_model = load_models()

    department_predictions = get_top_predictions(department_model, cleaned_complaint)
    urgency_predictions = get_top_predictions(urgency_model, cleaned_complaint)

    department_confidence = department_predictions[0]["score"]
    urgency_confidence = urgency_predictions[0]["score"]
    predicted_urgency = urgency_predictions[0]["label"]

    safety_matches = detect_safety_hazard(cleaned_complaint)
    location_result = extract_location(cleaned_complaint)

    review_reasons: list[str] = []

    if safety_matches:
        predicted_urgency = "critical"
        review_reasons.append(
            "Possible safety hazard detected; urgency escalated to critical"
        )

    if department_confidence < DEPARTMENT_LOW_CONFIDENCE_THRESHOLD:
        review_reasons.append("Low department prediction confidence")

    if urgency_confidence < URGENCY_LOW_CONFIDENCE_THRESHOLD:
        review_reasons.append("Low urgency prediction confidence")

    return {
        "complaint": cleaned_complaint,
        "department": department_predictions[0]["label"],
        "urgency": predicted_urgency,
        "department_confidence": department_confidence,
        "urgency_confidence": urgency_confidence,
        "department_alternatives": department_predictions,
        "urgency_alternatives": urgency_predictions,
        "possible_safety_hazard": bool(safety_matches),
        "matched_safety_phrases": safety_matches,
        "review_required": True,
        "review_reasons": review_reasons,
        "location": location_result["location"],
        "location_type": location_result["location_type"],
        "status": "Pending human review",
    }


if __name__ == "__main__":
    print("CivicPulse Complaint Prediction System")
    user_complaint = input("\nEnter your complaint: ")
    prediction = predict_complaint(user_complaint)
    print("\n========== PREDICTION RESULT ==========")
    for key, value in prediction.items():
        print(f"{key}: {value}")

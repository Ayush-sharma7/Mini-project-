
import joblib
from location_extractor import extract_location

from pathlib import Path

base = Path(__file__).resolve().parent.parent

department_model = joblib.load(
    base / "models" / "department_model.pkl"
)

urgency_model = joblib.load(
    base / "models" / "urgency_model.pkl"
)

SAFETY_PHRASES = [
    "hanging electric wire",
    "dangerous electric wire",
    "exposed electric wire",
    "live wire",
    "electric wire sparking",
    "sparking electric line",
    "electric pole falling",
    "gas leak",
    "fire spreading",
    "building collapse",
    "sewage overflowing into homes"
]


def get_top_predictions(model, complaint, count=3):
    probabilities = model.predict_proba([complaint])[0]
    classes = model.classes_

    results = sorted(
        zip(classes, probabilities),
        key=lambda item: item[1],
        reverse=True
    )

    return [
        {
            "label": label,
            "score": round(float(score), 4)
        }
        for label, score in results[:count]
    ]


def detect_safety_hazard(complaint):
    text = complaint.lower()

    matched_phrases = [
        phrase for phrase in SAFETY_PHRASES
        if phrase in text
    ]

    return matched_phrases


def predict_complaint(complaint):
    complaint = complaint.strip()

    if not complaint:
        raise ValueError("Complaint cannot be empty.")

    department_predictions = get_top_predictions(
        department_model, complaint
    )

    urgency_predictions = get_top_predictions(
        urgency_model, complaint
    )

    department_confidence = department_predictions[0]["score"]
    urgency_confidence = urgency_predictions[0]["score"]

    safety_matches = detect_safety_hazard(complaint)
    location_result = extract_location(complaint)

    review_reasons = []

    if safety_matches:
        review_reasons.append("Possible safety hazard detected")

    if department_confidence < 0.40:
        review_reasons.append("Low department prediction confidence")

    if urgency_confidence < 0.55:
        review_reasons.append("Low urgency prediction confidence")

    return {
        "complaint": complaint,
        "department": department_predictions[0]["label"],
        "urgency": urgency_predictions[0]["label"],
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
        "status": "Pending human review"
    }


if __name__ == "__main__":
    print("CivicPulse Complaint Prediction System")

    complaint = input("\nEnter your complaint: ")

    result = predict_complaint(complaint)

    print("\n========== PREDICTION RESULT ==========")

    for key, value in result.items():
        print(f"{key}: {value}")

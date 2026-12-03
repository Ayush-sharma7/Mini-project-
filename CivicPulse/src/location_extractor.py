
import re
import spacy

nlp = spacy.load("en_core_web_sm")

LOCATION_PATTERNS = [
    r"\b(?:near|at|in|around|opposite|outside|behind|beside)\s+((?:a|an|the)\s+)?([A-Z][a-zA-Z]*(?:\s+[A-Z][a-zA-Z]*){0,4}(?:\s+(?:railway station|bus stand|bus stop|market|hospital|school|college))?)"
]

GENERIC_LOCATIONS = {
    "school",
    "college",
    "hospital",
    "market",
    "road",
    "street",
    "railway station",
    "bus stand",
    "bus stop"
}


def extract_location(complaint):
    doc = nlp(complaint)

    locations = []

    for entity in doc.ents:
        if entity.label_ in ["GPE", "LOC", "FAC"]:
            location = entity.text.strip()

            if location.lower() not in GENERIC_LOCATIONS:
                locations.append(location)

    for pattern in LOCATION_PATTERNS:
        matches = re.findall(pattern, complaint, re.IGNORECASE)

        for article, phrase in matches:
            location = phrase.strip()
            normalized = location.lower()

            if normalized not in GENERIC_LOCATIONS:
                locations.append(location)

    unique_locations = list(dict.fromkeys(locations))

    if not unique_locations:
        return {
            "location": "Unknown",
            "location_type": "Not detected"
        }

    return {
        "location": unique_locations,
        "location_type": "Extracted from complaint"
    }


if __name__ == "__main__":
    complaint = input("Enter complaint: ")

    result = extract_location(complaint)

    print("\nLocation Extraction Result:")
    print(result)

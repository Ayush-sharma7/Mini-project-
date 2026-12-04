"""Location extraction utilities for CivicPulse complaints."""

from functools import lru_cache
import re
import spacy

# Proper-noun phrases following location prepositions (case-sensitive on the place name)
_PROPER_PLACE_PATTERN = re.compile(
    r"(?i:\b(?:near|at|in|around|opposite|outside|behind|beside|along|across|from)\s+"
    r"(?:(?:a|an|the)\s+)?)"
    r"([A-Z][a-zA-Z0-9'.-]*(?:\s+(?:[A-Z][a-zA-Z0-9'.-]*|\d+[a-zA-Z]*)){0,3}"
    r"(?:\s+(?i:railway\s+station|bus\s+stand|bus\s+stop|metro\s+station|market|hospital|school|college|nagar|colony|road|street|avenue|lane|park|bridge|chowk|square|circle))?)"
)

# Numbered civic zones such as Sector 14, Ward 7, Block B, Phase 2
_CIVIC_ZONE_PATTERN = re.compile(
    r"\b((?:Sector|Ward|Block|Phase|Zone|Plot|Gali|Lane|Cross|Main)\s+[-#]?\d+[A-Za-z]?|(?:Block|Phase|Zone)\s+[A-Z])\b",
    re.IGNORECASE,
)

GENERIC_LOCATIONS = {
    "school",
    "college",
    "hospital",
    "market",
    "road",
    "street",
    "avenue",
    "lane",
    "park",
    "railway station",
    "bus stand",
    "bus stop",
    "metro station",
    "home",
    "house",
    "my house",
    "area",
    "locality",
    "neighborhood",
    "neighbourhood",
    "city",
    "town",
    "village",
    "night",
    "morning",
    "evening",
    "afternoon",
    "today",
    "yesterday",
}

_TRAILING_STOP_WORDS = {"near", "at", "in", "around", "opposite", "outside", "behind", "beside", "and", "the"}


@lru_cache(maxsize=1)
def _get_nlp():
    """Load and cache the spaCy English NER model."""
    return spacy.load("en_core_web_sm")


def _clean_candidate(text: str) -> str:
    """Trim punctuation and trailing prepositions from a candidate location."""
    cleaned = text.strip(" \t\r\n.,;:!?\"'()")
    words = cleaned.split()
    while words and words[-1].lower() in _TRAILING_STOP_WORDS:
        words.pop()
    return " ".join(words)


def extract_location(complaint: str) -> dict:
    """Extract civic locations from a complaint string using spaCy NER and regex patterns."""
    if not complaint or not complaint.strip():
        return {"location": "Unknown", "location_type": "Not detected"}

    candidates: list[str] = []

    try:
        doc = _get_nlp()(complaint)
        for entity in doc.ents:
            if entity.label_ in {"GPE", "LOC", "FAC"}:
                cleaned = _clean_candidate(entity.text)
                if cleaned and cleaned.lower() not in GENERIC_LOCATIONS:
                    candidates.append(cleaned)
    except OSError:
        # Fallback cleanly to pattern matching if spaCy model is unavailable
        pass

    for match in _PROPER_PLACE_PATTERN.finditer(complaint):
        cleaned = _clean_candidate(match.group(1))
        if cleaned and cleaned.lower() not in GENERIC_LOCATIONS:
            candidates.append(cleaned)

    for match in _CIVIC_ZONE_PATTERN.finditer(complaint):
        cleaned = _clean_candidate(match.group(1))
        if cleaned and cleaned.lower() not in GENERIC_LOCATIONS:
            candidates.append(cleaned)

    # Deduplicate case-insensitively while preserving order; drop substrings of longer exact matches
    unique_locations: list[str] = []
    seen_lower: set[str] = set()
    for item in candidates:
        lowered = item.lower()
        if lowered in seen_lower or lowered in GENERIC_LOCATIONS or len(item) < 2:
            continue
        seen_lower.add(lowered)
        unique_locations.append(item)

    if not unique_locations:
        return {
            "location": "Unknown",
            "location_type": "Not detected",
        }

    return {
        "location": unique_locations,
        "location_type": "Extracted from complaint",
    }


def format_location(location) -> str:
    """Format stored location (string or list) into a human-readable string."""
    if isinstance(location, list):
        cleaned = [str(item).strip() for item in location if str(item).strip()]
        return ", ".join(cleaned) if cleaned else "Unknown"
    if isinstance(location, str) and location.strip():
        return location.strip()
    return "Unknown"


if __name__ == "__main__":
    complaint = input("Enter complaint: ")
    result = extract_location(complaint)
    print("\nLocation Extraction Result:")
    print(result)

"""Unit tests for CivicPulse NLP prediction and location extraction."""

from pathlib import Path
import sys
import unittest

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.location_extractor import extract_location, format_location
from src.predict import (
    detect_safety_hazard,
    get_supported_departments,
    predict_complaint,
)


class TestLocationExtractor(unittest.TestCase):
    def test_avoids_lowercase_false_positives(self):
        result = extract_location("Power failure in my house at night")
        self.assertEqual(result["location"], "Unknown")
        self.assertEqual(result["location_type"], "Not detected")

    def test_splits_compound_locations_cleanly(self):
        result = extract_location(
            "Water leakage in Krishna Nagar near Central Hospital since morning."
        )
        self.assertEqual(result["location_type"], "Extracted from complaint")
        locations = result["location"]
        self.assertIsInstance(locations, list)
        self.assertIn("Krishna Nagar", locations)
        self.assertIn("Central Hospital", locations)
        self.assertNotIn("Krishna Nagar near Central Hospital", locations)

    def test_extracts_numbered_civic_zones(self):
        result = extract_location("Broken streetlight in Sector 14 near MG Road")
        self.assertEqual(result["location_type"], "Extracted from complaint")
        self.assertIn("Sector 14", result["location"])
        self.assertIn("MG Road", result["location"])

    def test_empty_input_returns_unknown(self):
        self.assertEqual(
            extract_location("   "),
            {"location": "Unknown", "location_type": "Not detected"},
        )

    def test_format_location_handles_all_types(self):
        self.assertEqual(format_location(["Sector 14", "MG Road"]), "Sector 14, MG Road")
        self.assertEqual(format_location("Unknown"), "Unknown")
        self.assertEqual(format_location([]), "Unknown")
        self.assertEqual(format_location(None), "Unknown")


class TestPredictionPipeline(unittest.TestCase):
    def test_supported_departments_count(self):
        departments = get_supported_departments()
        self.assertEqual(len(departments), 9)
        self.assertIn("Electricity Department", departments)
        self.assertIn("Water Supply Department", departments)

    def test_input_validation(self):
        with self.assertRaises(ValueError):
            predict_complaint("")
        with self.assertRaises(ValueError):
            predict_complaint("abcd")
        with self.assertRaises(ValueError):
            predict_complaint("x" * 2001)

    def test_standard_prediction_structure(self):
        result = predict_complaint(
            "No water supply in Krishna Nagar for the last two days."
        )
        self.assertEqual(result["department"], "Water Supply Department")
        self.assertIn(result["urgency"], {"low", "medium", "high", "critical"})
        self.assertFalse(result["possible_safety_hazard"])
        self.assertEqual(len(result["department_alternatives"]), 3)
        self.assertEqual(len(result["urgency_alternatives"]), 3)
        self.assertTrue(result["review_required"])
        self.assertEqual(result["status"], "Pending human review")

    def test_safety_hazard_escalates_to_critical(self):
        matches = detect_safety_hazard(
            "There is a live electric wire sparking near Sector 14."
        )
        self.assertTrue(matches)
        result = predict_complaint(
            "There is a live electric wire sparking near Sector 14."
        )
        self.assertTrue(result["possible_safety_hazard"])
        self.assertEqual(result["urgency"], "critical")
        self.assertTrue(
            any("safety hazard" in r.lower() for r in result["review_reasons"])
        )


if __name__ == "__main__":
    unittest.main()

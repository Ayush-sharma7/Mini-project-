"""Headless Streamlit AppTest suite covering all CivicPulse dashboard pages."""

import os
from pathlib import Path
import sys
import tempfile
import unittest

from streamlit.testing.v1 import AppTest

BASE_DIR = Path(__file__).resolve().parent.parent
APP_PATH = BASE_DIR / "dashboard" / "app.py"
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from backend.database import initialize_database
from backend.main import ComplaintRequest, ReviewRequest, predict, review_complaint


class TestCivicPulseDashboard(unittest.TestCase):
    def setUp(self):
        self._tmp_dir = tempfile.TemporaryDirectory()
        self._db_path = Path(self._tmp_dir.name) / "test_ui_civicpulse.db"
        self._prev_db = os.environ.get("CIVICPULSE_DB_PATH")
        self._prev_api = os.environ.pop("CIVICPULSE_API_URL", None)
        os.environ["CIVICPULSE_DB_PATH"] = str(self._db_path)

        initialize_database(self._db_path)
        t1 = predict(
            ComplaintRequest(
                complaint="Water leakage in Krishna Nagar near Central Hospital."
            )
        )
        predict(
            ComplaintRequest(
                complaint="Live electric wire sparking near Sector 14 market."
            )
        )
        review_complaint(
            t1["complaint_id"],
            ReviewRequest(
                department="Water Supply Department",
                urgency="medium",
                status="Resolved",
                reviewer_notes="Repaired.",
                review_required=False,
            ),
        )

    def tearDown(self):
        if self._prev_db is None:
            os.environ.pop("CIVICPULSE_DB_PATH", None)
        else:
            os.environ["CIVICPULSE_DB_PATH"] = self._prev_db
        if self._prev_api is not None:
            os.environ["CIVICPULSE_API_URL"] = self._prev_api
        self._tmp_dir.cleanup()

    def test_dashboard_page_renders_metrics_charts_and_table(self):
        at = AppTest.from_file(str(APP_PATH), default_timeout=15).run()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.metric), 4)
        self.assertEqual(at.metric[0].value, "2")
        self.assertEqual(at.metric[3].value, "1")
        self.assertEqual(len(at.echarts_chart), 2)
        self.assertEqual(len(at.dataframe), 1)

    def test_submit_complaint_persists_prediction_result(self):
        at = AppTest.from_file(str(APP_PATH), default_timeout=15).run()
        at.switch_page("app_pages/submit_complaint.py").run()
        self.assertFalse(at.exception)

        # Short input triggers warning
        at.text_area(key="complaint_input_text").set_value("abc")
        at.form_submit_button[0].click().run()
        self.assertFalse(at.exception)
        self.assertTrue(at.warning)

        # Valid safety hazard complaint persists result cleanly
        at.text_area(key="complaint_input_text").set_value(
            "There is a gas leak near Ward 7 Bus Stand."
        )
        at.form_submit_button[0].click().run()
        self.assertFalse(at.exception)
        self.assertTrue(at.success)
        self.assertIsNotNone(at.session_state["last_submitted_prediction"])
        self.assertEqual(
            at.session_state["last_submitted_prediction"]["urgency"], "critical"
        )
        self.assertTrue(at.error)  # Safety hazard banner displayed

    def test_priority_queue_all_complaints_human_review_and_reports(self):
        at = AppTest.from_file(str(APP_PATH), default_timeout=15).run()

        # Priority queue
        at.switch_page("app_pages/priority_queue.py").run()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.metric), 3)

        # All complaints search & filter
        at.switch_page("app_pages/all_complaints.py").run()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.dataframe[0].value), 2)
        at.text_input(key="all_search_query").set_value("Sector 14").run()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.dataframe[0].value), 1)

        # Human review submission
        at.switch_page("app_pages/human_review.py").run()
        self.assertFalse(at.exception)
        at.form_submit_button[0].click().run()
        self.assertFalse(at.exception)

        # Reports & analytics
        at.switch_page("app_pages/reports.py").run()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.echarts_chart), 3)
        self.assertEqual(len(at.download_button), 1)


    def test_streamlit_cloud_entrypoint_loads(self):
        cloud_entry = BASE_DIR / "streamlit_app.py"
        at = AppTest.from_file(str(cloud_entry), default_timeout=15).run()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.metric), 4)


if __name__ == "__main__":
    unittest.main()

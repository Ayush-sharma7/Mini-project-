"""Integration tests for CivicPulse FastAPI backend and unified ASGI app."""

import os
from pathlib import Path
import sys
import tempfile
import unittest

from fastapi.testclient import TestClient

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from backend.database import initialize_database
from backend.main import app as fastapi_app
from app import app as unified_app


class TestCivicPulseAPI(unittest.TestCase):
    def setUp(self):
        self._tmp_dir = tempfile.TemporaryDirectory()
        self._db_path = Path(self._tmp_dir.name) / "test_civicpulse.db"
        self._prev_env = os.environ.get("CIVICPULSE_DB_PATH")
        os.environ["CIVICPULSE_DB_PATH"] = str(self._db_path)
        initialize_database(self._db_path)
        self.client_ctx = TestClient(fastapi_app)
        self.client = self.client_ctx.__enter__()

    def tearDown(self):
        self.client_ctx.__exit__(None, None, None)
        if self._prev_env is None:
            os.environ.pop("CIVICPULSE_DB_PATH", None)
        else:
            os.environ["CIVICPULSE_DB_PATH"] = self._prev_env
        self._tmp_dir.cleanup()

    def test_health_and_metadata(self):
        health_res = self.client.get("/health")
        self.assertEqual(health_res.status_code, 200)
        self.assertEqual(health_res.json()["status"], "healthy")

        meta_res = self.client.get("/metadata")
        self.assertEqual(meta_res.status_code, 200)
        self.assertEqual(len(meta_res.json()["departments"]), 9)
        self.assertIn("critical", meta_res.json()["urgencies"])

    def test_predict_list_review_stats_and_delete_flow(self):
        # Create normal complaint
        res1 = self.client.post(
            "/predict",
            json={"complaint": "Water pipeline leaking in Krishna Nagar since morning."},
        )
        self.assertEqual(res1.status_code, 200)
        data1 = res1.json()
        cid1 = data1["complaint_id"]
        self.assertEqual(data1["department"], "Water Supply Department")
        self.assertIn("Krishna Nagar", data1["location"])

        # Create safety hazard complaint
        res2 = self.client.post(
            "/predict",
            json={"complaint": "Live electric wire sparking outside Sector 14 market."},
        )
        self.assertEqual(res2.status_code, 200)
        data2 = res2.json()
        cid2 = data2["complaint_id"]
        self.assertTrue(data2["possible_safety_hazard"])
        self.assertEqual(data2["urgency"], "critical")

        # Filter by safety hazard
        hazard_list = self.client.get("/complaints", params={"safety_hazard": True})
        self.assertEqual(hazard_list.status_code, 200)
        self.assertEqual(hazard_list.json()["total"], 1)
        self.assertEqual(hazard_list.json()["complaints"][0]["id"], cid2)

        # Single lookup & 404
        self.assertEqual(self.client.get(f"/complaints/{cid1}").status_code, 200)
        self.assertEqual(self.client.get("/complaints/999999").status_code, 404)

        # Review validation errors
        bad_dept = self.client.put(
            f"/complaints/{cid1}/review",
            json={"department": "Unknown Dept", "urgency": "high", "status": "Approved"},
        )
        self.assertEqual(bad_dept.status_code, 400)

        # Valid review update with notes
        rev_res = self.client.put(
            f"/complaints/{cid1}/review",
            json={
                "department": "Water Supply Department",
                "urgency": "high",
                "status": "Resolved",
                "reviewer_notes": "Dispatch team fixed valve.",
                "review_required": False,
            },
        )
        self.assertEqual(rev_res.status_code, 200)
        self.assertFalse(rev_res.json()["review_required"])
        self.assertEqual(rev_res.json()["reviewer_notes"], "Dispatch team fixed valve.")

        # Stats reflect both tickets
        stats = self.client.get("/stats").json()
        self.assertEqual(stats["total"], 2)
        self.assertEqual(stats["resolved"], 1)
        self.assertEqual(stats["safety_hazards"], 1)
        self.assertEqual(stats["pending_reviews"], 1)

        # Delete ticket
        del_res = self.client.delete(f"/complaints/{cid1}")
        self.assertEqual(del_res.status_code, 200)
        self.assertEqual(self.client.get(f"/complaints/{cid1}").status_code, 404)

    def test_unified_asgi_mount_serves_api_health(self):
        with TestClient(unified_app) as client:
            res = client.get("/api/health")
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.json()["status"], "healthy")


if __name__ == "__main__":
    unittest.main()

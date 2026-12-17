import unittest
from copy import deepcopy

from fastapi.testclient import TestClient

from src.app import activities, app


class UnregisterTests(unittest.TestCase):
    def setUp(self):
        self.original_activities = deepcopy(activities)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        self.addCleanup(self.restore_activities)

    def restore_activities(self):
        activities.clear()
        activities.update(self.original_activities)

    def test_unregister_removes_only_selected_participant(self):
        response = self.client.delete(
            "/activities/Chess%20Club/participants",
            params={"email": "michael@mergington.edu"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("Unregistered", response.json()["message"])
        updated = self.client.get("/activities").json()
        self.assertEqual(
            updated["Chess Club"]["participants"], ["daniel@mergington.edu"]
        )
        self.assertEqual(
            updated["Programming Class"],
            self.original_activities["Programming Class"],
        )

    def test_unregister_unknown_activity(self):
        response = self.client.delete(
            "/activities/Unknown/participants",
            params={"email": "michael@mergington.edu"},
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"], "Activity not found")
        self.assertEqual(activities, self.original_activities)

    def test_unregister_missing_participant(self):
        response = self.client.delete(
            "/activities/Chess%20Club/participants",
            params={"email": "missing@mergington.edu"},
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(
            response.json()["detail"], "Student is not signed up for this activity"
        )
        self.assertEqual(activities, self.original_activities)

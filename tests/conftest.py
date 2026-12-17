from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from src.app import activities, app


@pytest.fixture(autouse=True)
def activity_data():
    original = deepcopy(activities)
    seeded = {
        "Chess Club": {
            "description": "Play chess",
            "schedule": "Fridays",
            "max_participants": 12,
            "participants": ["michael@mergington.edu", "daniel@mergington.edu"],
        },
        "Art Club": {
            "description": "Make art",
            "schedule": "Mondays",
            "max_participants": 10,
            "participants": [],
        },
    }
    try:
        activities.clear()
        activities.update(deepcopy(seeded))
        yield seeded
    finally:
        activities.clear()
        activities.update(original)


@pytest.fixture
def client(activity_data):
    with TestClient(app) as test_client:
        yield test_client

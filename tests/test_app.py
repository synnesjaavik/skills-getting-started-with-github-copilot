import pytest


def test_list_activities(client, activity_data):
    response = client.get("/activities")

    assert response.status_code == 200
    assert response.json() == activity_data


def test_signup_and_unregister_flow(client, activity_data):
    email = "new+student@mergington.edu"
    response = client.post(
        "/activities/Art%20Club/signup", params={"email": email}
    )

    assert response.status_code == 200
    assert response.json() == {"message": f"Signed up {email} for Art Club"}
    updated = client.get("/activities").json()
    assert updated["Art Club"]["participants"] == [email]
    assert updated["Chess Club"] == activity_data["Chess Club"]

    response = client.delete(
        "/activities/Art%20Club/participants", params={"email": email}
    )

    assert response.status_code == 200
    assert response.json() == {"message": f"Unregistered {email} from Art Club"}
    assert client.get("/activities").json() == activity_data

    response = client.delete(
        "/activities/Art%20Club/participants", params={"email": email}
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Student is not signed up for this activity"}
    assert client.get("/activities").json() == activity_data


def test_duplicate_signup_does_not_change_activities(client, activity_data):
    response = client.post(
        "/activities/Chess%20Club/signup",
        params={"email": "michael@mergington.edu"},
    )

    assert response.status_code == 400
    assert response.json() == {"detail": "Student already signed up for this activity"}
    assert client.get("/activities").json() == activity_data


def test_unregister_removes_only_selected_participant(client, activity_data):
    response = client.delete(
        "/activities/Chess%20Club/participants",
        params={"email": "michael@mergington.edu"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": "Unregistered michael@mergington.edu from Chess Club"
    }
    updated = client.get("/activities").json()
    assert updated["Chess Club"]["participants"] == ["daniel@mergington.edu"]
    assert updated["Art Club"] == activity_data["Art Club"]


@pytest.mark.parametrize(
    ("method", "endpoint"),
    [("POST", "signup"), ("DELETE", "participants")],
)
def test_unknown_activity(client, activity_data, method, endpoint):
    response = client.request(
        method,
        f"/activities/Unknown/{endpoint}",
        params={"email": "michael@mergington.edu"},
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Activity not found"}
    assert client.get("/activities").json() == activity_data


def test_unregister_missing_participant(client, activity_data):
    response = client.delete(
        "/activities/Chess%20Club/participants",
        params={"email": "missing@mergington.edu"},
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Student is not signed up for this activity"}
    assert client.get("/activities").json() == activity_data


@pytest.mark.parametrize(
    ("method", "endpoint"),
    [("POST", "signup"), ("DELETE", "participants")],
)
def test_email_is_required(client, activity_data, method, endpoint):
    response = client.request(method, f"/activities/Chess%20Club/{endpoint}")

    assert response.status_code == 422
    assert any(
        error["loc"] == ["query", "email"] and error["type"] == "missing"
        for error in response.json()["detail"]
    )
    assert client.get("/activities").json() == activity_data

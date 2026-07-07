from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from src import app as app_module


@pytest.fixture
def client():
    app_module.activities = deepcopy(app_module.original_activities)
    with TestClient(app_module.app) as test_client:
        yield test_client


# ============================================================================
# GET /activities tests
# ============================================================================


def test_get_activities_returns_all_activities(client):
    """Test that GET /activities returns all available activities."""
    response = client.get("/activities")

    assert response.status_code == 200
    activities = response.json()
    assert isinstance(activities, dict)
    assert len(activities) > 0
    assert "Chess Club" in activities
    assert "Programming Class" in activities


def test_get_activities_returns_activity_structure(client):
    """Test that each activity has the required fields."""
    response = client.get("/activities")
    activities = response.json()

    for activity_name, activity_data in activities.items():
        assert "description" in activity_data
        assert "schedule" in activity_data
        assert "max_participants" in activity_data
        assert "participants" in activity_data
        assert isinstance(activity_data["participants"], list)


def test_get_activities_includes_participant_count(client):
    """Test that participants are correctly listed."""
    response = client.get("/activities")
    activities = response.json()

    chess_club = activities["Chess Club"]
    assert "michael@mergington.edu" in chess_club["participants"]
    assert "daniel@mergington.edu" in chess_club["participants"]
    assert len(chess_club["participants"]) == 2


# ============================================================================
# POST /activities/{activity_name}/signup tests
# ============================================================================


def test_signup_adds_participant_to_activity(client):
    """Test that a student can sign up for an activity."""
    response = client.post(
        "/activities/Chess%20Club/signup?email=neustudent@mergington.edu"
    )

    assert response.status_code == 200
    assert "Signed up" in response.json()["message"]

    activities = client.get("/activities").json()
    assert "neustudent@mergington.edu" in activities["Chess Club"]["participants"]


def test_signup_fails_for_nonexistent_activity(client):
    """Test that signup fails for an activity that doesn't exist."""
    response = client.post(
        "/activities/Nonexistent%20Activity/signup?email=test@mergington.edu"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_signup_prevents_duplicate_registration(client):
    """Test that a student cannot sign up for the same activity twice."""
    first_response = client.post(
        "/activities/Chess%20Club/signup?email=duplicate@mergington.edu"
    )
    assert first_response.status_code == 200

    second_response = client.post(
        "/activities/Chess%20Club/signup?email=duplicate@mergington.edu"
    )
    assert second_response.status_code == 400
    assert "already signed up" in second_response.json()["detail"].lower()

    activities = client.get("/activities").json()
    assert activities["Chess Club"]["participants"].count(
        "duplicate@mergington.edu"
    ) == 1


def test_signup_allows_multiple_activities_per_student(client):
    """Test that a student can sign up for multiple different activities."""
    email = "multi@mergington.edu"

    chess_response = client.post(
        f"/activities/Chess%20Club/signup?email={email}"
    )
    gym_response = client.post(
        f"/activities/Gym%20Class/signup?email={email}"
    )

    assert chess_response.status_code == 200
    assert gym_response.status_code == 200

    activities = client.get("/activities").json()
    assert email in activities["Chess Club"]["participants"]
    assert email in activities["Gym Class"]["participants"]


def test_signup_respects_special_characters_in_activity_name(client):
    """Test signup works with activity names containing special characters."""
    response = client.post(
        "/activities/Programming%20Class/signup?email=test@mergington.edu"
    )

    assert response.status_code == 200


# ============================================================================
# DELETE /activities/{activity_name}/participants/{email} tests
# ============================================================================


def test_delete_participant_unregisters_user(client):
    """Test that a participant can be unregistered from an activity."""
    response = client.delete(
        "/activities/Chess%20Club/participants/michael@mergington.edu"
    )

    assert response.status_code == 200
    assert "unregistered" in response.json()["message"].lower()

    activities = client.get("/activities").json()
    assert "michael@mergington.edu" not in activities["Chess Club"]["participants"]


def test_delete_participant_returns_404_for_unknown_participant(client):
    """Test that deleting a non-existent participant returns 404."""
    response = client.delete(
        "/activities/Chess%20Club/participants/unknown@mergington.edu"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Participant not found"


def test_delete_participant_returns_404_for_unknown_activity(client):
    """Test that deleting from a non-existent activity returns 404."""
    response = client.delete(
        "/activities/Nonexistent%20Activity/participants/test@mergington.edu"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_delete_participant_removes_only_specific_participant(client):
    """Test that deleting a participant only removes that participant."""
    # Add multiple participants
    client.post("/activities/Chess%20Club/signup?email=student1@mergington.edu")
    client.post("/activities/Chess%20Club/signup?email=student2@mergington.edu")

    # Delete only one
    response = client.delete(
        "/activities/Chess%20Club/participants/student1@mergington.edu"
    )

    assert response.status_code == 200

    activities = client.get("/activities").json()
    assert "student1@mergington.edu" not in activities["Chess Club"]["participants"]
    assert "student2@mergington.edu" in activities["Chess Club"]["participants"]
    assert "daniel@mergington.edu" in activities["Chess Club"]["participants"]


# ============================================================================
# Root endpoint tests
# ============================================================================


def test_root_redirects_to_static_index(client):
    """Test that the root endpoint redirects to the static index.html."""
    response = client.get("/", follow_redirects=False)

    assert response.status_code == 307
    assert "/static/index.html" in response.headers["location"]

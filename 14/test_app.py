import os
import sys
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import app as cuttrack


@pytest.fixture
def client(tmp_path):
    cuttrack.DB_PATH = str(tmp_path / "test_cuttrack.db")
    cuttrack.init_db(seed=False)
    cuttrack.app.config["TESTING"] = True
    with cuttrack.app.test_client() as c:
        yield c


def test_homepage_loads(client):
    res = client.get("/")
    assert res.status_code == 200
    assert b"CutTrack Pro" in res.data


def test_meal_crud_and_totals(client):
    r = client.post("/api/meals", json={
        "log_date": "2026-12-11", "name": "Chicken Breast",
        "calories": 330, "protein": 62, "carbs": 0, "fat": 7
    })
    assert r.status_code == 201
    meal_id = r.get_json()["id"]

    day = client.get("/api/day?date=2026-12-11").get_json()
    assert day["totals"]["calories"] == 330
    assert day["totals"]["protein"] == 62

    d = client.delete(f"/api/meals/{meal_id}")
    assert d.status_code == 200
    assert len(client.get("/api/day?date=2026-12-11").get_json()["meals"]) == 0


def test_workout_and_metrics_and_trends(client):
    w = client.post("/api/workouts", json={
        "log_date": "2026-12-11", "exercise": "Weighted Chin-Up",
        "weight_kg": 15.0, "reps": 8, "rpe": 10.0
    })
    assert w.status_code == 201
    w_id = w.get_json()["id"]

    m = client.post("/api/metrics", json={
        "log_date": "2026-12-11", "steps": 15000, "bodyweight_kg": 73.8
    })
    assert m.status_code == 200

    trends = client.get("/api/trends").get_json()
    assert len(trends) == 1
    assert trends[0]["bodyweight_kg"] == 73.8

    assert client.delete(f"/api/workouts/{w_id}").status_code == 200


def test_csv_export(client):
    client.post("/api/meals", json={
        "log_date": "2026-12-11", "name": "Eggs",
        "calories": 288, "protein": 24, "carbs": 2, "fat": 20
    })
    res = client.get("/api/export/csv")
    assert res.status_code == 200
    assert "text/csv" in res.content_type
    text = res.data.decode("utf-8")
    assert "Date,Food,Calories" in text
    assert "Eggs" in text

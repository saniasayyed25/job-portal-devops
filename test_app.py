import pytest
from app import app, init_db


@pytest.fixture
def client():
    app.config["TESTING"] = True
    init_db()
    with app.test_client() as client:
        yield client


def test_home_page(client):
    res = client.get("/")
    assert res.status_code == 200
    assert b"HireFlow" in res.data


def test_jobs_page_and_search(client):
    res = client.get("/jobs?q=DevOps")
    assert res.status_code == 200
    assert b"DevOps" in res.data


def test_health_endpoint(client):
    res = client.get("/health")
    assert res.status_code == 200
    data = res.get_json()
    assert data["status"] == "ok"


def test_api_jobs_endpoint(client):
    res = client.get("/api/jobs")
    assert res.status_code == 200
    data = res.get_json()
    assert isinstance(data, list)
    assert len(data) >= 1


def test_recruiter_login_and_dashboard(client):
    res = client.post(
        "/login",
        data={"email": "recruiter@demo.com", "password": "demo123"},
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Recruiter Dashboard" in res.data

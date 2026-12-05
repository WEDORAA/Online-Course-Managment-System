import pytest
from app import app

@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client

def test_login_page_loads(client):
    res = client.get("/")
    assert res.status_code == 200

def test_invalid_login_rejected(client):
    res = client.post("/", data={"email": "999999", "password": "wrong"})
    assert b"Invalid University ID/Email or Password" in res.data

def test_admin_login_and_dashboard_access(client):
    res = client.post("/", data={"email": "1111", "password": "1111"}, follow_redirects=True)
    assert res.status_code == 200
    assert b"System Administrator" in res.data

def test_unauthorized_dashboard_redirect(client):
    res = client.get("/dashboard")
    assert res.status_code == 302

def test_unauthorized_file_access_blocked(client):
    res = client.get("/uploads/sample.pdf")
    assert res.status_code == 403
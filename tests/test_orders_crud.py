from fastapi.testclient import TestClient


def test_orders_crud_memory(make_app):
    app = make_app(
        environment="local",
        data_backend="memory",
        cache_enabled=False,
        rate_limit_enabled=False,
    )
    client = TestClient(app)

    # Create
    payload = {
        "patient_first_name": "Jane",
        "patient_last_name": "Doe",
        "patient_dob": "1990-05-12",
        "description": "CBC panel",
    }
    r = client.post("/api/v1/orders", json=payload)
    assert r.status_code == 201, r.text
    created = r.json()
    oid = created["id"]

    # Get
    r = client.get(f"/api/v1/orders/{oid}")
    assert r.status_code == 200
    assert r.json()["patient_first_name"] == "Jane"

    # List
    r = client.get("/api/v1/orders?limit=10")
    assert r.status_code == 200
    assert any(item["id"] == oid for item in r.json())

    # Update
    r = client.put(f"/api/v1/orders/{oid}", json={"status": "processing"})
    assert r.status_code == 200
    assert r.json()["status"] == "processing"

    # Delete
    r = client.delete(f"/api/v1/orders/{oid}")
    assert r.status_code == 204

    # Get deleted
    r = client.get(f"/api/v1/orders/{oid}")
    assert r.status_code == 404


def test_auth_required_in_staging(make_app):
    app = make_app(environment="staging", data_backend="memory")
    client = TestClient(app)
    # Use a body-less endpoint to ensure auth runs before validation
    r = client.get("/api/v1/orders")
    assert r.status_code == 401


def test_validation_invalid_dob(make_app):
    app = make_app(environment="local", data_backend="memory")
    client = TestClient(app)
    bad = {
        "patient_first_name": "A",
        "patient_last_name": "B",
        "patient_dob": "05/12/1990",  # invalid; expects YYYY-MM-DD
    }
    r = client.post("/api/v1/orders", json=bad)
    assert r.status_code == 422


def test_root_metadata(make_app):
    app = make_app(environment="local", data_backend="memory")
    client = TestClient(app)
    r = client.get("/")
    assert r.status_code == 200
    payload = r.json()
    assert payload["name"]
    assert payload["version"]
    assert "/api/v1/orders" in payload["api_versions"]["v1"]["orders"]["list"]

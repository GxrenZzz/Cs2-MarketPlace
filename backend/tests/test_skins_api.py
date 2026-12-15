from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_create_skin_invalid_float(admin_headers):
    payload = {
        "name": "Dragon Lore",
        "weapon": "AWP",
        "rarity": "Covert",
        "min_float": -0.1,
        "max_float": 0.5,
        "price": 1000.0,
    }

    response = client.post("/skins", json=payload, headers=admin_headers)

    assert response.status_code == 422

    errors = response.json()["detail"]

    assert errors[0]["loc"] == ["body", "min_float"]


# tests/test_skins_api.py

# Sample request body
skin_payload = {
    "name": "Redline",
    "weapon": "AK-47",
    "rarity": "Classified",
    "min_float": 0.1,
    "max_float": 0.3,
    "price": 25.5,
}


def test_create_skin(client, admin_headers):
    response = client.post("/skins", json=skin_payload, headers=admin_headers)

    assert response.status_code == 201

    data = response.json()

    assert data["id"] == 1
    assert data["name"] == "Redline"
    assert data["weapon"] == "AK-47"


def test_get_all_skins(client, admin_headers):
    # First create a skin
    client.post("/skins", json=skin_payload, headers=admin_headers)

    response = client.get("/skins")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["name"] == "Redline"


def test_get_all_skins(client, admin_headers):
    create_response = client.post("/skins", json=skin_payload, headers=admin_headers)

    assert create_response.status_code == 201

    response = client.get("/skins")

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert data["total"] == 1
    assert data["limit"] == 20
    assert data["offset"] == 0

    assert data["items"][0]["name"] == skin_payload["name"]


def test_update_skin(client, admin_headers):
    # Create a skin
    client.post("/skins", json=skin_payload, headers=admin_headers)

    updated_payload = {
        "name": "Redline Updated",
        "weapon": "AK-47",
        "rarity": "Classified",
        "min_float": 0.01,
        "max_float": 0.07,
        "price": 100.0,
    }

    response = client.put("/skins/1", json=updated_payload, headers=admin_headers)

    assert response.status_code == 200
    assert response.json()["name"] == "Redline Updated"
    assert response.json()["price"] == 100.0


def test_delete_skin(client, admin_headers):
    # Create a skin
    client.post("/skins", json=skin_payload, headers=admin_headers)

    response = client.delete("/skins/1", headers=admin_headers)

    assert response.status_code == 204
    assert response.content == b""

    # Verify that the skin was deleted
    get_response = client.get("/skins/1")

    assert get_response.status_code == 404
    assert get_response.json() == {
        "message": "Skin Not Found",
        "code": 404,
        "details": "The requested skin does not exist.",
    }


# Missing resource tests


def test_get_nonexistent_skin(client):
    response = client.get("/skins/999")

    assert response.status_code == 404
    assert response.json() == {
        "message": "Skin Not Found",
        "code": 404,
        "details": "The requested skin does not exist.",
    }


def test_update_nonexistent_skin(client, admin_headers):
    response = client.put("/skins/999", json=skin_payload, headers=admin_headers)

    assert response.status_code == 404
    assert response.json() == {
        "message": "Skin Not Found",
        "code": 404,
        "details": "The requested skin does not exist.",
    }


def test_delete_nonexistent_skin(client, admin_headers):
    response = client.delete("/skins/999", headers=admin_headers)

    assert response.status_code == 404
    assert response.json() == {
        "message": "Skin Not Found",
        "code": 404,
        "details": "The requested skin does not exist.",
    }


def test_repository_isolation(client):
    response = client.get("/skins")

    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0, "limit": 20, "offset": 0}


def test_get_skin_by_id(client, admin_headers):
    create_response = client.post("/skins", json=skin_payload, headers=admin_headers)

    assert create_response.status_code == 201

    skin_id = create_response.json()["id"]

    response = client.get(f"/skins/{skin_id}")

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == skin_id
    assert data["name"] == skin_payload["name"]
    assert data["weapon"] == skin_payload["weapon"]
    assert data["rarity"] == skin_payload["rarity"]

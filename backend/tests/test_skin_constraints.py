from sqlalchemy import text


def test_duplicate_skin_returns_409(client,admin_headers):
    payload = {
        "name": "Redline",
        "weapon": "AK-47",
        "rarity": "Classified",
        "price": 25.50,
        "min_float": 0.1,
        "max_float": 0.3,
        "collection": "Phoenix"
    }

    first_response = client.post("/skins", json=payload,headers=admin_headers)

    assert first_response.status_code == 201

    second_response = client.post("/skins", json=payload,headers=admin_headers)

    assert second_response.status_code == 409

    response = client.get("/skins")

    assert response.status_code == 200
    assert response.json()["total"] == 1

"""
This tests the behavior associated with your PostgreSQL composite uniqueness constraint:
"""

def test_same_name_different_weapon(client,admin_headers):
    payload = {
        "name": "Redline",
        "weapon": "AK-47",
        "rarity": "Classified",
        "price": 25.50,
        "min_float": 0.1,
        "max_float": 0.3,
        "collection": "Phoenix"
    }

    first_response = client.post("/skins", json=payload,headers=admin_headers)

    assert first_response.status_code == 201

    second_payload = {
        **payload,
        "weapon": "AWP"
    }

    second_response = client.post(
        "/skins",
        json=second_payload
        ,headers=admin_headers
    )

    assert second_response.status_code == 201

    assert first_response.json()["id"] != second_response.json()["id"]

    response = client.get("/skins")

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 2
    assert len(data["items"]) == 2

    assert {
        (item["name"], item["weapon"])
        for item in data["items"]
    } == {
        ("Redline", "AK-47"),
        ("Redline", "AWP")
    }

"""Your database enforces composite uniqueness, not individual name uniqueness."""

def test_duplicate_update_returns_409(client, populated_catalogue,admin_headers):
    skin_a = populated_catalogue[0]
    skin_b = populated_catalogue[1]

    payload = {
        "name": skin_a["name"],
        "weapon": skin_a["weapon"],
        "rarity": skin_b["rarity"],
        "price": skin_b["price"],
        "min_float": skin_b["min_float"],
        "max_float": skin_b["max_float"],
        "collection": skin_b["collection"]
    }

    response = client.put(
        f"/skins/{skin_b['id']}",
        json=payload,
        headers = admin_headers
    )

    assert response.status_code == 409

    response = client.get(f"/skins/{skin_b['id']}")

    assert response.status_code == 200
    assert response.json() == skin_b

    response = client.get("/skins")

    assert response.status_code == 200
    assert response.json()["total"] == 5

"""
We deliberately attempt to rename Skin B to Skin A while keeping the same weapon.
"""

def test_delete_skin_with_listing_returns_409(
    client,
    populated_catalogue,
    db_session,
    admin_headers
):
    skin = populated_catalogue[0]
    skin_id = skin["id"]

    db_session.execute(
        text(
            """
            INSERT INTO listings (skin_id, listing_price)
            VALUES (:skin_id, :listing_price)
            """
        ),
        {
            "skin_id": skin_id,
            "listing_price": 30.00
        }
    )

    db_session.commit()

    response = client.delete(f"/skins/{skin_id}",headers=admin_headers)

    assert response.status_code == 409

    response = client.get(f"/skins/{skin_id}",headers=admin_headers)

    assert response.status_code == 200
    assert response.json() == skin

    listing_count = db_session.execute(
        text(
            """
            SELECT COUNT(*)
            FROM listings
            WHERE skin_id = :skin_id
            """
        ),
        {"skin_id": skin_id}
    ).scalar_one()

    assert listing_count == 1

"""
Assertion	Purpose
DELETE returns 409	Referenced skin cannot be deleted
GET returns 200	Skin still exists
Response equals original skin	Skin data remains unchanged
Listing count equals 1	Associated listing remains intact

Why are we using raw SQL?
We are inserting a listing directly into PostgreSQL because our current test targets skin deletion rather than a listing creation endpoint.
"""
def test_unicode_skin_persistence(client,admin_headers):
    payload = {
        "name": "龍王 – Dragon King™",
        "weapon": "AK-47",
        "rarity": "Classified",
        "price": 25.50,
        "min_float": 0.1,
        "max_float": 0.3,
        "collection": "コレクション"
    }

    response = client.post("/skins", json=payload,headers=admin_headers)

    assert response.status_code == 201

    created_skin = response.json()
    skin_id = created_skin["id"]

    assert created_skin["name"] == payload["name"]
    assert created_skin["collection"] == payload["collection"]

    response = client.get(f"/skins/{skin_id}")

    assert response.status_code == 200

    data = response.json()

    assert data["name"] == payload["name"]
    assert data["collection"] == payload["collection"]

"""
Character type	    Example
Chinese characters	 龍王
Japanese characters	 コレクション
Special punctuation	 –
Trademark symbol	   ™
Latin characters	   Dragon King

This is particularly relevant to an international marketplace where skin names and collection names may contain multilingual characters.
"""

def test_collection_update_persistence(client, populated_catalogue,admin_headers):
    skin = populated_catalogue[0]
    skin_id = skin["id"]

    payload = {
        "name": skin["name"],
        "weapon": skin["weapon"],
        "rarity": skin["rarity"],
        "price": skin["price"],
        "min_float": skin["min_float"],
        "max_float": skin["max_float"],
        "collection": "新しいコレクション"
    }

    response = client.put(
        f"/skins/{skin_id}",
        json=payload,
        headers=admin_headers
    )

    assert response.status_code == 200
    assert response.json()["collection"] == payload["collection"]

    response = client.get(f"/skins/{skin_id}")

    assert response.status_code == 200
    assert response.json()["collection"] == payload["collection"]

    response = client.get(
        "/skins",
        params={"collection": payload["collection"]}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1
    assert len(data["items"]) == 1
    assert data["items"][0]["id"] == skin_id

    response = client.get(
        "/skins",
        params={"collection": "Alpha"}
    )

    assert response.status_code == 200
    assert response.json()["total"] == 2

    assert all(
        item["id"] != skin_id
        for item in response.json()["items"]
    )

"""This verifies the updation of skin a lead to an independent collection after updation"""

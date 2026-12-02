
def test_filter_by_weapon(client, populated_catalogue):
  response = client.get(
      "/skins",
      params={"weapon": "AK-47"}
  )

  assert response.status_code == 200

  data = response.json()

  assert data["total"] == 2
  assert len(data["items"]) == 2

  assert all(
      item["weapon"] == "AK-47"
      for item in data["items"]
  )

  assert {item["name"] for item in data["items"]} == {
      "Skin A", "Skin B"
  }

"""What this test verifies
Assertion	Purpose
status_code == 200	Successful API request
total == 2	Correct filtered database count
len(items) == 2	Correct number of returned records
all(...)	Every returned record matches the weapon filter
Set comparison	Exactly the expected skins are returned
"""


def test_filter_by_rarity(client, populated_catalogue):
    response = client.get(
        "/skins",
        params={"rarity": "Covert"}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 2
    assert len(data["items"]) == 2

    assert all(
        item["rarity"] == "Covert"
        for item in data["items"]
    )

    assert {item["name"] for item in data["items"]} == {
        "Skin A", "Skin C"
    }

"""
What this test verifies
Component	Expected behavior
Router	Accepts a valid Rarity enum value
Service	Forwards the rarity filter
Repository	Applies the correct SQL condition
Total count	Returns 2
Matching records	Skin A and Skin C
"""

def test_filter_by_collection(client, populated_catalogue):
    response = client.get(
        "/skins",
        params={"collection": "Alpha"}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 3
    assert len(data["items"]) == 3

    assert all(
        item["collection"] == "Alpha"
        for item in data["items"]
    )

    assert {item["name"] for item in data["items"]} == {
        "Skin A", "Skin D", "Skin E"
    }

"""
What this test verifies
This test also indirectly verifies that our newly migrated collection column supports persistence, retrieval, filtering and response serialization.
Skin	Collection	Expected
Skin A	Alpha	Included
Skin B	Bravo	Excluded
Skin C	Bravo	Excluded
Skin D	Alpha	Included
Skin E	Alpha	Included
"""
def test_combined_filters(client, populated_catalogue):
    response = client.get(
        "/skins",
        params={
            "weapon": "AK-47",
            "rarity": "Covert"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1
    assert len(data["items"]) == 1

    item = data["items"][0]

    assert item["weapon"] == "AK-47"
    assert item["rarity"] == "Covert"
    assert item["name"] == "Skin A"

"""
What this test verifies
Both filtering conditions must be satisfied simultaneously using SQL AND, rather than OR.

SELECT *
FROM skins
WHERE weapon = 'AK-47'
AND rarity = 'Covert'
ORDER BY id;
"""

def test_all_three_filters(client, populated_catalogue):
    response = client.get(
        "/skins",
        params={
            "weapon": "AK-47",
            "rarity": "Covert",
            "collection": "Bravo"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 0
    assert data["items"] == []
    assert data["limit"] == 20
    assert data["offset"] == 0

"""
Each filter independently matches existing skins, but no skin satisfies all three conditions.
"""

def test_filter_no_matches(client, populated_catalogue):
    response = client.get(
        "/skins",
        params={"weapon": "Unknown"}
    )

    assert response.status_code == 200

    assert response.json() == {
        "items": [],
        "total": 0,
        "limit": 20,
        "offset": 0
    }

"""
An unsuccessful search is not an application error. The endpoint should return HTTP 200 with an empty collection rather than HTTP 404.
"""

def test_invalid_rarity(client, populated_catalogue):
    response = client.get(
        "/skins",
        params={"rarity": "InvalidRarity"}
    )

    assert response.status_code == 422

    data = response.json()

    assert any(
        error["loc"] == ["query", "rarity"]
        for error in data["detail"]
    )

"""
What this test verifies
Your router uses the Rarity enum to validate incoming query parameters.
"""

def test_unfiltered_catalogue(client, populated_catalogue):
    response = client.get("/skins")

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 5
    assert len(data["items"]) == 5
    assert data["limit"] == 20
    assert data["offset"] == 0

    assert {item["name"] for item in data["items"]} == {
        "Skin A",
        "Skin B",
        "Skin C",
        "Skin D",
        "Skin E"
    }

"""
When no filters are supplied, the repository should return every record within the default pagination limit.
"""
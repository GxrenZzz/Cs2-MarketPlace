import pytest


def test_pagination_limit(client, populated_catalogue):
    response = client.get(
        "/skins",
        params={"limit": 2}
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 2
    assert data["total"] == 5
    assert data["limit"] == 2
    assert data["offset"] == 0

    assert [item["id"] for item in data["items"]] == [
        skin["id"] for skin in populated_catalogue[:2]
    ]

"""
It verifies that the total count is independent of the pagination limit.And it retreive the skins in order.
"""

def test_pagination_offset(client, populated_catalogue):
    response = client.get(
        "/skins",
        params={"limit": 2, "offset": 2}
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 2
    assert data["total"] == 5
    assert data["limit"] == 2
    assert data["offset"] == 2

    assert [item["id"] for item in data["items"]] == [
        skin["id"] for skin in populated_catalogue[2:4]
    ]

"""
The slice populated_catalogue[2:4] retrieves the expected third and fourth records from our fixture.
"""

def test_pagination_no_overlap(client, populated_catalogue):
    all_ids = []

    for offset in (0, 2, 4):
        response = client.get(
            "/skins",
            params={"limit": 2, "offset": offset}
        )

        assert response.status_code == 200

        data = response.json()

        assert data["total"] == 5
        assert data["limit"] == 2
        assert data["offset"] == offset
        assert len(data["items"]) == min(2, 5 - offset)

        all_ids.extend(
            item["id"] for item in data["items"]
        )

    assert len(all_ids) == 5
    assert len(set(all_ids)) == 5

    assert all_ids == [
        skin["id"] for skin in populated_catalogue
    ]

"""
Assertion	Purpose
len(all_ids) == 5	All five records are retrieved
len(set(all_ids)) == 5	No duplicate records across pages
all_ids == [...]	No missing records and correct ordering
data["total"] == 5	Total remains consistent across pages
extend() because we want a single flat list of IDs collected across all pages.
"""

def test_deterministic_ordering(client, populated_catalogue):
    expected_ids = sorted(
        skin["id"] for skin in populated_catalogue
    )

    for _ in range(3):
        response = client.get("/skins")

        assert response.status_code == 200

        data = response.json()

        assert data["total"] == 5

        actual_ids = [
            item["id"] for item in data["items"]
        ]

        assert actual_ids == expected_ids

"""
What this test verifies
Your repository explicitly defines the ordering using:
.order_by(Skin.id)
"""

def test_filter_with_pagination(client, populated_catalogue):
    response = client.get(
        "/skins",
        params={
            "collection": "Alpha",
            "limit": 1,
            "offset": 1
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 3
    assert len(data["items"]) == 1
    assert data["limit"] == 1
    assert data["offset"] == 1

    item = data["items"][0]

    assert item["name"] == "Skin D"
    assert item["collection"] == "Alpha"
    assert item["id"] == populated_catalogue[3]["id"]

"""
detects incorrect filtering, incorrect pagination and incorrect total-count calculation in a single request.
"""

def test_offset_beyond_total(client, populated_catalogue):
    response = client.get(
        "/skins",
        params={"limit": 2, "offset": 10}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["items"] == []
    assert data["total"] == 5
    assert data["limit"] == 2
    assert data["offset"] == 10

"""
When the requested offset exceeds the number of available records, the API must return an empty page while preserving the actual total count.
"""

@pytest.mark.parametrize(
    "params, invalid_field",
    [
        ({"limit": 0}, "limit"),
        ({"limit": -1}, "limit"),
        ({"limit": 101}, "limit"),
        ({"offset": -1}, "offset"),
        ({"limit": "abc"}, "limit"),
        ({"offset": "abc"}, "offset"),
    ]
)
def test_invalid_pagination(client, params, invalid_field):
    response = client.get("/skins", params=params)

    assert response.status_code == 422

    data = response.json()

    assert any(
        error["loc"] == ["query", invalid_field]
        for error in data["detail"]
    )

"""
Input	    Reason for rejection	   Expected
limit=0	      Below minimum	           422
limit=-1	   Negative limit	           422
limit=101	    Above maximum	           422
offset=-1	   Negative offset	         422
limit=abc	  Invalid data type	         422
offset=abc	Invalid data type	         422
"""

@pytest.mark.parametrize(
    "limit, offset, expected_count",
    [
        (1, 0, 1),
        (100, 0, 5),
        (2, 4, 1),
        (2, 5, 0),
    ]
)
def test_pagination_boundaries(
    client,
    populated_catalogue,
    limit,
    offset,
    expected_count
):
    response = client.get(
        "/skins",
        params={"limit": limit, "offset": offset}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 5
    assert data["limit"] == limit
    assert data["offset"] == offset
    assert len(data["items"]) == expected_count

    assert [item["id"] for item in data["items"]] == [
        skin["id"]
        for skin in populated_catalogue[offset:offset + limit]
    ]

"""
What this test verifies
Boundary Value Analysis (BVA) — a testing technique that targets values at and around the boundaries of valid inputs.

Limit	  Offset	  Returned	  Purpose
1	        0	         1	   Minimum allowed limit
100	      0	         5	   Maximum allowed limit
2	        4	         1	   Partial final page
2	        5	         0	   Exact offset boundary
"""

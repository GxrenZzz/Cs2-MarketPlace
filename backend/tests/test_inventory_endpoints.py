"""Week 4 Day 2: PostgreSQL-backed inventory endpoint tests.
Run from backend: pytest tests/test_inventory_endpoints.py -v
Uses existing client, db_session, make_user and admin_headers fixtures.
"""
from unittest.mock import Mock

import pytest
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.core.errors import InvalidFloatValueError
from app.modules.inventory.models import InventoryItem
from app.modules.inventory.router import create_inventory_item
from app.modules.inventory.schemas import InventoryItemCreate
from app.modules.inventory.service import InventoryItemService

LIST = '/me/inventory'
GRANT = '/admin/inventory-items'


def headers(user):
    return {'Authorization': f'Bearer {create_access_token(user.id)}'}


@pytest.fixture
def skin_id(client, admin_headers):
    response = client.post('/skins', headers=admin_headers, json={
        'name': 'Inventory Endpoint Test', 'weapon': 'AK-47',
        'rarity': 'Covert', 'collection': 'Alpha', 'price': 25.50,
        'min_float': 0.1, 'max_float': 0.3,
    })
    assert response.status_code == 201, response.text
    return response.json()['id']


def payload(owner_id, skin_id, **overrides):
    return {'owner_id': owner_id, 'skin_id': skin_id,
            'float_value': 0.2, 'pattern_seed': 321} | overrides


def grant(client, admin_headers, owner_id, skin_id, **overrides):
    response = client.post(GRANT, headers=admin_headers,
                           json=payload(owner_id, skin_id, **overrides))
    assert response.status_code == 201, response.text
    return response.json()


def count_items(db_session):
    return db_session.scalar(select(func.count()).select_from(InventoryItem))


@pytest.fixture
def owned_items(client, admin_headers, make_user, skin_id):
    a, b = make_user(), make_user()
    first = grant(client, admin_headers, a.id, skin_id)
    other = grant(client, admin_headers, b.id, skin_id)
    second = grant(client, admin_headers, a.id, skin_id)
    third = grant(client, admin_headers, a.id, skin_id)
    return a, b, [first, second, third], other


def test_grant_persists(client, admin_headers, make_user, skin_id, db_session):
    user = make_user()
    item = grant(client, admin_headers, user.id, skin_id)
    # Independent session/transaction, not the session used by the POST.
    with Session(bind=db_session.get_bind()) as verification_session:
        row = verification_session.get(InventoryItem, item['id'])
        assert row is not None
        assert row.owner_id == user.id
        assert row.skin_id == skin_id
        assert row.float_value == pytest.approx(0.2)
        assert row.pattern_seed == 321
        assert row.acquired_at is not None
    assert item['acquired_at']


def test_list_only_own_items(client, owned_items):
    a, b, own, other = owned_items
    for user, expected in [(a, own), (b, [other])]:
        response = client.get(LIST, headers=headers(user))
        assert response.status_code == 200, response.text
        assert [r['id'] for r in response.json()] == [r['id'] for r in expected]
        assert all(r['owner_id'] == user.id for r in response.json())


def test_client_cannot_override_owner(client, owned_items):
    a, b, own, _ = owned_items
    response = client.get(LIST, headers=headers(a), params={'owner_id': b.id})
    assert response.status_code == 200
    assert [r['id'] for r in response.json()] == [r['id'] for r in own]


def test_owned_detail(client, owned_items):
    a, _, own, _ = owned_items
    response = client.get(f'{LIST}/{own[0]["id"]}', headers=headers(a))
    assert response.status_code == 200
    assert response.json() == own[0]


def test_cross_user_and_missing_are_indistinguishable(client, owned_items):
    a, b, own, other = owned_items
    missing_id = max(r['id'] for r in own + [other]) + 1000
    denied = client.get(f'{LIST}/{other["id"]}', headers=headers(a))
    missing = client.get(f'{LIST}/{missing_id}', headers=headers(a))
    reverse = client.get(f'{LIST}/{own[0]["id"]}', headers=headers(b))
    assert denied.status_code == missing.status_code == reverse.status_code == 404
    assert denied.json() == missing.json() == reverse.json()
    assert denied.json() == {'message': 'Inventory item not found', 'code': 404,
                             'details': 'The requested inventory item was not found.'}


def test_admin_has_no_ownership_bypass(client, admin_headers, owned_items):
    _, _, own, _ = owned_items
    response = client.get(f'{LIST}/{own[0]["id"]}', headers=admin_headers)
    assert response.status_code == 404
    response = client.get(LIST, headers=admin_headers)
    assert response.status_code == 200
    assert response.json() == []


def test_empty_inventory(client, make_user):
    response = client.get(LIST, headers=headers(make_user()))
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize('offset,indices', [(0, [0, 1]), (2, [2]), (3, []), (100, [])])
def test_pagination_is_owner_scoped(client, owned_items, offset, indices):
    a, _, own, _ = owned_items
    response = client.get(LIST, headers=headers(a), params={'limit': 2, 'offset': offset})
    assert response.status_code == 200, response.text
    assert [r['id'] for r in response.json()] == [own[i]['id'] for i in indices]


@pytest.mark.parametrize('params', [{'limit': 0}, {'limit': 101}, {'offset': -1},
                                    {'limit': 'abc'}, {'offset': 'abc'}, {'limit': '1.5'}])
def test_invalid_pagination(client, make_user, params):
    assert client.get(LIST, headers=headers(make_user()), params=params).status_code == 422


def test_invalid_path_id(client, make_user):
    assert client.get(f'{LIST}/abc', headers=headers(make_user())).status_code == 422


@pytest.mark.parametrize('path', [LIST, LIST + '/1'])
def test_anonymous_reads_denied(client, path):
    assert client.get(path).status_code == 401


def test_invalid_token_denied(client):
    assert client.get(LIST, headers={'Authorization': 'Bearer invalid'}).status_code == 401


def test_anonymous_grant_denied(client, make_user, skin_id, db_session):
    user = make_user()
    before = count_items(db_session)
    assert client.post(GRANT, json=payload(user.id, skin_id)).status_code == 401
    assert count_items(db_session) == before


def test_regular_user_cannot_grant(client, make_user, skin_id, db_session):
    user = make_user()
    before = count_items(db_session)
    response = client.post(GRANT, headers=headers(user), json=payload(user.id, skin_id))
    assert response.status_code == 403
    assert count_items(db_session) == before


@pytest.mark.parametrize('value', [0.1, 0.3])
def test_grant_accepts_skin_boundaries(client, admin_headers, make_user, skin_id, value):
    item = grant(client, admin_headers, make_user().id, skin_id, float_value=value)
    assert item['float_value'] == pytest.approx(value)


@pytest.mark.parametrize('value', [0.099, 0.301, -0.01, 1.01])
def test_invalid_float_creates_no_item(client, admin_headers, make_user, skin_id, db_session, value):
    user = make_user()
    before = count_items(db_session)
    response = client.post(GRANT, headers=admin_headers, json=payload(user.id, skin_id, float_value=value))
    assert response.status_code == 422, response.text
    assert count_items(db_session) == before
    # A subsequent valid request must still work.
    grant(client, admin_headers, user.id, skin_id)
    assert count_items(db_session) == before + 1


@pytest.mark.parametrize('missing_field', ['owner_id', 'skin_id'])
def test_missing_reference_creates_no_item(client, admin_headers, make_user, skin_id, db_session, missing_field):
    user = make_user()
    data = payload(user.id, skin_id)
    data[missing_field] = 999999
    before = count_items(db_session)
    response = client.post(GRANT, headers=admin_headers, json=data)
    assert response.status_code == 404, response.text
    assert count_items(db_session) == before


@pytest.mark.parametrize('field,value', [('owner_id', 999999), ('skin_id', 999999), ('float_value', 1.01)])
def test_database_constraints(db_session, make_user, skin_id, field, value):
    user = make_user()
    data = payload(user.id, skin_id)
    data[field] = value
    db_session.add(InventoryItem(**data))
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()
    assert count_items(db_session) == 0


@pytest.mark.parametrize('failure_stage', ['create', 'commit'])
def test_router_rolls_back_and_propagates(failure_stage):
    db = Mock(spec=Session)
    service = Mock(spec=InventoryItemService)
    error = InvalidFloatValueError() if failure_stage == 'create' else RuntimeError('commit failed')
    if failure_stage == 'create':
        service.create_inventory_item.side_effect = error
    else:
        db.commit.side_effect = error
    with pytest.raises(type(error)) as caught:
        create_inventory_item(data=InventoryItemCreate(**payload(1, 1)), db=db,
                              inventory_item_service=service)
    assert caught.value is error
    db.rollback.assert_called_once_with()
    if failure_stage == 'create':
        db.commit.assert_not_called()
    else:
        db.commit.assert_called_once_with()

"""Week 4 Day 1: run with pytest tests/test_inventory.py -v from backend.
Unit tests use mocks; no live database writes. Architecture audit is static.
"""

import ast
from datetime import datetime, timezone
from decimal import Decimal
from importlib.util import resolve_name
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.errors import InvalidFloatValueError, SkinNotFoundError, UserNotFoundError
from app.modules.inventory.dependencies import get_inventory_item_service
from app.modules.inventory.models import InventoryItem
from app.modules.inventory.repository import InventoryItemRepository
from app.modules.inventory.schemas import InventoryItemCreate, InventoryItemRead
from app.modules.inventory.service import InventoryItemService
from app.modules.skins.service import SkinService
from app.modules.users.repository import SqlAlchemyUserRepository
from app.modules.users.service import UserService


def payload(**overrides):
    return InventoryItemCreate(
        **(
            {"owner_id": 1, "skin_id": 10, "float_value": 0.35, "pattern_seed": 321}
            | overrides
        )
    )


@pytest.fixture
def deps():
    repo = Mock(spec=InventoryItemRepository)
    users = Mock(spec=UserService)
    skins = Mock(spec=SkinService)
    users.get_user_by_id.return_value = SimpleNamespace(id=1)
    skins.get_skin.return_value = {
        "min_float": Decimal("0.100"), "max_float":Decimal("0.700")
    }
    repo.create_inventory_item.return_value = SimpleNamespace(id=101)
    return SimpleNamespace(
        repo=repo,
        users=users,
        skins=skins,
        service=InventoryItemService(repo, users, skins),
    )


@pytest.mark.parametrize("value", [0.1, 0.35, 0.7])
def test_create_valid_item_including_boundaries(deps, value):
    data = payload(float_value=value)
    assert (
        deps.service.create_inventory_item(data)
        is deps.repo.create_inventory_item.return_value
    )
    deps.users.get_user_by_id.assert_called_once_with(1)
    deps.skins.get_skin.assert_called_once_with(10)
    deps.repo.create_inventory_item.assert_called_once_with(data)


@pytest.mark.parametrize("value", [0.099, 0.701])
def test_reject_float_outside_skin_range(deps, value):
    with pytest.raises(InvalidFloatValueError) as exc:
        deps.service.create_inventory_item(payload(float_value=value))
    assert exc.value.code == 422
    deps.repo.create_inventory_item.assert_not_called()


def test_range_is_specific_to_selected_skin(deps):
    deps.skins.get_skin.return_value["min_float"] = Decimal("0.400")
    deps.skins.get_skin.return_value["max_float"]= Decimal("0.900")
    with pytest.raises(InvalidFloatValueError):
        deps.service.create_inventory_item(payload(float_value=0.35))
    deps.repo.create_inventory_item.assert_not_called()
    data = payload(float_value=0.9)
    deps.service.create_inventory_item(data)
    deps.repo.create_inventory_item.assert_called_once_with(data)


def test_missing_owner_stops_creation(deps):
    deps.users.get_user_by_id.side_effect = UserNotFoundError()
    with pytest.raises(UserNotFoundError) as exc:
        deps.service.create_inventory_item(payload(owner_id=999))
    assert exc.value.code == 404
    deps.users.get_user_by_id.assert_called_once_with(999)
    deps.skins.get_skin.assert_not_called()
    deps.repo.create_inventory_item.assert_not_called()


def test_missing_skin_stops_creation(deps):
    deps.skins.get_skin.side_effect = SkinNotFoundError()
    with pytest.raises(SkinNotFoundError):
        deps.service.create_inventory_item(payload(skin_id=999))
    deps.skins.get_skin.assert_called_once_with(999)
    deps.repo.create_inventory_item.assert_not_called()


@pytest.mark.parametrize(
    "value", [-0.01, 1.01, float("nan"), float("inf"), float("-inf")]
)
def test_schema_rejects_invalid_global_float(value):
    with pytest.raises(ValidationError):
        payload(float_value=value)


@pytest.mark.parametrize(
    "field,value", [("owner_id", 0), ("owner_id", -1), ("skin_id", 0), ("skin_id", -1)]
)
def test_schema_rejects_invalid_ids(field, value):
    with pytest.raises(ValidationError):
        payload(**{field: value})


def test_pattern_seed_is_required():
    data = payload().model_dump(exclude={"pattern_seed"})
    with pytest.raises(ValidationError):
        InventoryItemCreate(**data)


def test_read_schema_from_attributes():
    item = SimpleNamespace(
        **payload().model_dump(), id=101, acquired_at=datetime.now(timezone.utc)
    )
    result = InventoryItemRead.model_validate(item)
    assert result.id == 101
    assert result.model_dump(exclude={"id", "acquired_at"}) == payload().model_dump()


def test_user_lookup_returns_user():
    repo = Mock(spec=SqlAlchemyUserRepository)
    user = SimpleNamespace(id=1)
    repo.get_user_by_id.return_value = user
    assert UserService(repo).get_user_by_id(1) is user
    repo.get_user_by_id.assert_called_once_with(1)


def test_user_lookup_raises_when_missing():
    repo = Mock(spec=SqlAlchemyUserRepository)
    repo.get_user_by_id.return_value = None
    with pytest.raises(UserNotFoundError):
        UserService(repo).get_user_by_id(999)


def test_user_repository_lookup_executes_query():
    session = Mock(spec=Session)
    user = SimpleNamespace(id=1)
    session.execute.return_value.scalar_one_or_none.return_value = user
    assert SqlAlchemyUserRepository(session).get_user_by_id(1) is user
    stmt = session.execute.call_args.args[0]
    assert 1 in stmt.compile().params.values()
    session.execute.return_value.scalar_one_or_none.assert_called_once_with()


def test_repository_flushes_without_committing():
    session = Mock(spec=Session)
    data = payload()
    item = InventoryItemRepository(session).create_inventory_item(data)
    assert isinstance(item, InventoryItem)
    for field, value in data.model_dump().items():
        assert getattr(item, field) == value
    session.add.assert_called_once_with(item)
    session.flush.assert_called_once_with()
    session.refresh.assert_called_once_with(item)
    assert [c[0] for c in session.method_calls] == ["add", "flush", "refresh"]
    session.commit.assert_not_called()


def test_dependency_factory_wires_instances():
    session = Mock(spec=Session)
    users = Mock(spec=UserService)
    skins = Mock(spec=SkinService)
    service = get_inventory_item_service(
        db=session, user_service=users, skin_service=skins
    )
    assert isinstance(service, InventoryItemService)
    assert service.user_service is users
    assert service.skin_service is skins
    assert isinstance(service.repository, InventoryItemRepository)
    assert service.repository.session is session


def test_model_metadata():
    table = InventoryItem.__table__
    assert table.name == "inventory_items"
    assert set(table.columns.keys()) == {
        "id",
        "owner_id",
        "skin_id",
        "float_value",
        "pattern_seed",
        "acquired_at",
    }
    assert table.c.id.primary_key
    assert {fk.target_fullname for fk in table.foreign_keys} == {"users.id", "skins.id"}
    assert all(not col.nullable for col in table.columns)
    assert table.c.acquired_at.type.timezone
    assert table.c.acquired_at.server_default is not None
    assert {tuple(i.columns.keys()) for i in table.indexes} >= {
        ("owner_id",),
        ("skin_id",),
    }
    assert any(c.name == "ck_inventory_float_range" for c in table.constraints)


def test_module_boundaries_and_no_cycles():
    root = Path(__file__).resolve().parents[1] / "app" / "modules"
    allowed = {
        "users": set(),
        "skins": set(),
        "inventory": {"users", "skins"},
        "listings": {"inventory"},
    }
    graph = {name: set() for name in allowed}
    violations = []
    for path in root.rglob("*.py"):
        parts = path.relative_to(root).parts
        source = parts[0]
        if source not in graph or len(parts) < 2:
            continue
        package = ".".join(("app", "modules", *parts[:-1]))
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                base = node.module or ""
                if node.level:
                    base = resolve_name("." * node.level + base, package)
                names = [base + "." + a.name for a in node.names]
            else:
                continue
            for name in names:
                bits = name.split(".")
                if bits[:2] != ["app", "modules"] or len(bits) < 3 or bits[2] == source:
                    continue
                target = bits[2]
                graph[source].add(target)
                layer = bits[3] if len(bits) > 3 else ""
                permitted = layer == "service" or (
                    path.name == "dependencies.py" and layer == "dependencies"
                )
                if target not in allowed[source] or not permitted:
                    violations.append(f"{path.relative_to(root)}:{node.lineno}: {name}")
    assert not violations, "\n".join(violations)

    def visit(node, active, done):
        assert node not in active, f"Circular dependency: {node}"
        if node in done:
            return
        for target in graph.get(node, ()):
            visit(target, active | {node}, done)
        done.add(node)

    done = set()
    for node in graph:
        visit(node, set(), done)

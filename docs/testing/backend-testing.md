# Backend Testing Strategy

## 1. Overview

The CS2 Marketplace backend uses Pytest, FastAPI TestClient, SQLAlchemy, PostgreSQL and Alembic to verify API behavior, database integrity and schema migrations.

## 2. Testing Infrastructure

- **Pytest:** Test execution, fixtures and parameterized testing.
- **FastAPI TestClient:** HTTP endpoint testing.
- **PostgreSQL:** Database integration testing.
- **SQLAlchemy:** Database sessions and persistence.
- **Alembic:** Database schema migration management.
- **MagicMock:** Controlled database failure simulation.

## 3. Database Isolation

The project maintains separate development and testing databases.

| Environment | Database |
|---|---|
| Development | cs2_marketplace_dev |
| Testing | cs2_test |

The test infrastructure validates the target database before destructive cleanup operations.

Alembic migrations initialize the test schema. Function-scoped fixtures truncate application tables before and after database-dependent tests.

## 4. Test Suite Organization

| Module | Responsibility | Cases |
|---|---|---:|
| test_skin_schemas.py | Schema validation | 6 |
| test_skins_api.py | CRUD operations | 10 |
| test_skin_filtering.py | Catalogue filtering | 8 |
| test_skin_pagination.py | Pagination and boundary conditions | 16 |
| test_skin_constraints.py | Database constraints | 4 |
| test_skin_persistence.py | Unicode and collection persistence | 2 |
| test_database_errors.py | Database failure and recovery | 3 |
| test_migrations.py | Migration and database isolation | 3 |
| **Total** | | **52** |

Shared fixtures are maintained in `tests/conftest.py`.

## 5. Verified Behaviors

- Skin CRUD operations and schema validation.
- Weapon, rarity and collection filtering.
- Combined filtering conditions.
- Offset-based pagination and deterministic ordering.
- Empty results and pagination boundary conditions.
- Composite uniqueness for skin name and weapon.
- HTTP 409 responses for duplicate records.
- Foreign key protection during skin deletion.
- Unicode data persistence and filtering.
- HTTP 503 responses for simulated database connection failures.
- Application recovery after simulated database failures.
- Alembic migration revision consistency.
- Structural migration downgrade and upgrade.
- Test database isolation and post-suite cleanup.

## 6. Running Tests

Execute commands from the backend directory with the project environment configured and PostgreSQL running.

Run the complete test suite:

`pytest tests/ -q`

Run tests with detailed output:

`pytest tests/ -x -vv`

Run a specific test module:

`pytest tests/test_skin_filtering.py -x -vv`

## 7. Verified Results

- Total test cases: 52
- Passed: 52
- Failed: 0
- Pass rate: 100%
- Warnings: 1
- Remaining test database skin records after verified cleanup: 0
- Remaining test database listing records after verified cleanup: 0

The pass rate describes executed test cases, not source code coverage.

## 8. Known Limitations and Technical Debt

- Starlette reports a deprecation warning concerning httpx.
- Actual PostgreSQL server outage and restart recovery have not been tested.
- Offset-based pagination may produce inconsistent pages during concurrent catalogue changes.
- Downgrading the collection migration removes stored collection values.
- Migration tests assume sequential execution.
- Source code coverage has not been measured.
- Historical development database modifications have not been independently audited.

## 9. Future Improvements

- Introduce automated code coverage reporting.
- Integrate the test suite into CI.
- Resolve dependency deprecation warnings.
- Expand real database outage and recovery testing.
- Evaluate cursor-based pagination as the catalogue grows.
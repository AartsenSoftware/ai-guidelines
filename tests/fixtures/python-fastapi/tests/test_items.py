"""Tests for the item endpoints."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.store import ItemStore, get_store


@pytest.fixture
def client() -> Iterator[TestClient]:
    store = ItemStore()
    app.dependency_overrides[get_store] = lambda: store
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_create_and_fetch_item(client: TestClient) -> None:
    created = client.post("/items", json={"name": "Lamp", "price_cents": 1999})
    assert created.status_code == 201
    assert client.get(f"/items/{created.json()['id']}").json() == created.json()


def test_unknown_item_is_not_found(client: TestClient) -> None:
    assert client.get("/items/42").status_code == 404


@pytest.mark.parametrize("payload", [{"name": "", "price_cents": 1}, {"name": "Lamp", "price_cents": -1}])
def test_invalid_item_is_rejected(client: TestClient, payload: dict[str, object]) -> None:
    assert client.post("/items", json=payload).status_code == 422

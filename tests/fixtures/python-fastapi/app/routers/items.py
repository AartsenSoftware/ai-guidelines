"""Endpoints for items."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth import require_api_key
from app.models import ItemIn, ItemOut
from app.store import ItemStore, get_store

router = APIRouter(prefix="/items", tags=["items"], dependencies=[Depends(require_api_key)])

Store = Annotated[ItemStore, Depends(get_store)]


@router.get("")
def list_items(store: Store) -> list[ItemOut]:
    """Return every item."""
    return store.all()


@router.post("", status_code=status.HTTP_201_CREATED)
def create_item(item: ItemIn, store: Store) -> ItemOut:
    """Create an item."""
    return store.add(item)


@router.get("/{item_id}")
def get_item(item_id: int, store: Store) -> ItemOut:
    """Return one item."""
    item = store.get(item_id)
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    return item

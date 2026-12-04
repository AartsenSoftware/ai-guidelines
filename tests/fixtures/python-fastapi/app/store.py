"""In-memory storage for items."""

from dataclasses import dataclass, field

from app.models import ItemIn, ItemOut


@dataclass
class ItemStore:
    """Keeps items for the lifetime of the process."""

    _items: dict[int, ItemOut] = field(default_factory=dict)
    _next_id: int = 1

    def add(self, item: ItemIn) -> ItemOut:
        """Store a new item and return it with its identifier."""
        stored = ItemOut(id=self._next_id, name=item.name, price_cents=item.price_cents)
        self._items[stored.id] = stored
        self._next_id += 1
        return stored

    def get(self, item_id: int) -> ItemOut | None:
        """Return the item with this identifier, or None when there is none."""
        return self._items.get(item_id)

    def all(self) -> list[ItemOut]:
        """Return every item, oldest first."""
        return list(self._items.values())


_store = ItemStore()


def get_store() -> ItemStore:
    """Dependency that provides the shared store."""
    return _store

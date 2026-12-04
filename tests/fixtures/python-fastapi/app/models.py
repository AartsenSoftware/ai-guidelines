"""Request and response models."""

from pydantic import BaseModel, Field


class ItemIn(BaseModel):
    """An item as a client submits it."""

    name: str = Field(min_length=1, max_length=100)
    price_cents: int = Field(ge=0)


class ItemOut(BaseModel):
    """An item as a client sees it."""

    id: int
    name: str
    price_cents: int

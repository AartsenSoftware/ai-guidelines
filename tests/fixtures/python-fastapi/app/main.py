"""Application wiring."""

from fastapi import FastAPI

from app.routers import items

app = FastAPI(title="Pilot API")
app.include_router(items.router)

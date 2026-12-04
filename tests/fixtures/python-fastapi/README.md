# Pilot API

A small FastAPI service used to test the AI Guidelines installer and to check that agents load
the right rule files. It is a fixture, not a product.

```sh
python -m venv .venv && . .venv/bin/activate
python -m pip install -e ".[dev]"
python -m pytest
uvicorn app.main:app --reload
```

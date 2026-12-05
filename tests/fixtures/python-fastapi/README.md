# Pilot API

A small FastAPI service used to test the AI Guidelines installer and to check that agents load
the right rule files. It is a fixture, not a product.

```sh
python -m venv .venv && . .venv/bin/activate
python -m pip install -e ".[dev]"
python -m pytest
export PILOT_API_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
uvicorn app.main:app --reload
```

Every request to an `/items` endpoint needs the header `X-API-Key` with the value of
`PILOT_API_KEY`. While that variable is not set, every request to these endpoints is refused.
To call the API from a second shell, run `echo "$PILOT_API_KEY"` in the first, export the same
value as `PILOT_API_KEY` in the second, then:

```sh
curl -H "X-API-Key: $PILOT_API_KEY" http://127.0.0.1:8000/items
```

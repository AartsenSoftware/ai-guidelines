# FastAPI reference

## PY-FASTAPI-004

Without an output model, FastAPI serialises whatever the endpoint returns, including fields that
were never meant to leave the service.

```python
class User(BaseModel):  # internal
    id: int
    email: str
    password_hash: str


class UserOut(BaseModel):  # what a client may see
    id: int
    email: str


@router.get("/users/{user_id}")
def get_user(user_id: int, users: Users) -> UserOut:
    return users.get(user_id)  # filtered to UserOut by the return annotation
```

## PY-FASTAPI-011

FastAPI runs a `def` endpoint in a thread pool, so blocking code is safe there. An `async def`
endpoint runs on the event loop: one blocking call stalls every other request.

```python
# Wrong: `requests` blocks the event loop.
@router.get("/rates")
async def rates() -> Rates:
    return Rates(**requests.get(RATES_URL).json())


# Right: either a plain function ...
@router.get("/rates")
def rates() -> Rates:
    return Rates(**requests.get(RATES_URL).json())


# ... or an async client.
@router.get("/rates")
async def rates(client: HttpClient) -> Rates:
    response = await client.get(RATES_URL)
    return Rates(**response.json())
```

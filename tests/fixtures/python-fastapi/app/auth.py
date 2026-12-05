"""API key authentication for the item endpoints."""

import os
import secrets
from typing import Annotated

from fastapi import Depends, HTTPException, Security, status
from fastapi.security import APIKeyHeader

API_KEY_ENV = "PILOT_API_KEY"

_api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def get_expected_api_key() -> str | None:
    """Dependency that provides the API key clients must send, read from the environment."""
    return os.environ.get(API_KEY_ENV) or None


def require_api_key(
    sent: Annotated[str | None, Security(_api_key_header)],
    expected: Annotated[str | None, Depends(get_expected_api_key)],
) -> None:
    """Refuse the request unless it carries the configured API key.

    Every request is refused while no key is configured.
    """
    if expected is None or sent is None:
        valid = False
    else:
        valid = secrets.compare_digest(sent.encode(), expected.encode())
    if not valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key",
            headers={"WWW-Authenticate": "APIKey"},
        )

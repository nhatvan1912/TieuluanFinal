"""
Shared API dependencies for AI Service.
Provides JWT validation and common utilities
for integration with the ecom-final gateway.

Security fix: In DEBUG mode, missing tokens are now logged with a warning
and return a synthetic payload (user_id=0) instead of None. This prevents
downstream code from silently operating without identity context.
Invalid/expired tokens always raise 401 regardless of DEBUG mode.
"""

import logging
from typing import Optional
from fastapi import Header, HTTPException
from jose import JWTError, jwt
from app.config import settings

logger = logging.getLogger(__name__)


async def verify_token(
    authorization: Optional[str] = Header(default=None),
) -> dict:
    """
    Verify JWT token from the gateway.
    Compatible with ecom-final JWT auth (Section 4.4).

    Behavior:
        - Valid token: returns decoded payload.
        - Missing token + DEBUG: returns a synthetic guest payload and logs
          a warning. This allows local testing while keeping a non-None
          return value that downstream code can safely use.
        - Missing token + PRODUCTION: raises 401.
        - Invalid/expired token: always raises 401 (even in DEBUG).

    Args:
        authorization: Bearer token from Authorization header

    Returns:
        Decoded token payload (always a dict, never None)
    """
    if authorization is None:
        if settings.DEBUG:
            logger.warning(
                "No Authorization header provided. DEBUG mode: using guest payload. "
                "This MUST NOT happen in production."
            )
            return {"user_id": 0, "role": "guest", "debug": True}
        raise HTTPException(
            status_code=401,
            detail="Authorization header required",
        )

    try:
        # Extract token from "Bearer <token>"
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() != "bearer":
            raise HTTPException(
                status_code=401,
                detail="Invalid authentication scheme",
            )

        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        return payload

    except JWTError as e:
        logger.warning("JWT validation failed: %s", str(e))
        # Invalid/expired tokens are ALWAYS rejected, even in DEBUG.
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
        )

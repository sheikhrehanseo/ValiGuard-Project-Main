"""
JWT issuing/verification, secret hardening, and auth decorators.

Tokens are HS256-signed, carry the wallet address as `sub`, and expire after
JWT_TTL_SECONDS (24h by default). The signing secret comes from the
VALIGUARD_JWT_SECRET env var; placeholder or weak values are rejected, and a
per-process random secret is used in non-production environments so tokens
never silently validate with known strings.
"""

import logging
import os
import secrets
from datetime import datetime, timedelta, timezone
from functools import wraps
from typing import Dict, Optional, Set

import jwt
from flask import g, jsonify, request

logger = logging.getLogger(__name__)

JWT_TTL_SECONDS = 24 * 60 * 60  # 24 hours
JWT_ISSUER = "valiguard-api"
JWT_ALGORITHM = "HS256"
MIN_JWT_SECRET_LENGTH = 16

_INSECURE_SECRET_PLACEHOLDERS = frozenset({
    "change-me",
    "changeme",
    "change_me",
    "secret",
    "default",
    "dev-secret",
    "dev-key-change-in-production",
    "replace-me",
    "your-secret-here",
    "valiguard",
})

_jwt_secret: Optional[str] = None


def _is_production() -> bool:
    return (
        os.getenv("FLASK_ENV", "").strip().lower() == "production"
        or os.getenv("VALIGUARD_ENV", "").strip().lower() == "production"
    )


def _is_insecure_secret(secret: str) -> bool:
    cleaned = secret.strip()
    if len(cleaned) < MIN_JWT_SECRET_LENGTH:
        return True
    return cleaned.lower() in _INSECURE_SECRET_PLACEHOLDERS


def reset_jwt_secret_cache() -> None:
    """Clear the cached signing secret (intended for tests)."""
    global _jwt_secret
    _jwt_secret = None


def get_jwt_secret() -> str:
    """Resolve a validated JWT signing secret (rejecting placeholders)."""
    global _jwt_secret
    if _jwt_secret is None:
        raw_secret = os.getenv("VALIGUARD_JWT_SECRET", "").strip()
        if raw_secret and not _is_insecure_secret(raw_secret):
            _jwt_secret = raw_secret
        else:
            if _is_production():
                raise RuntimeError(
                    "VALIGUARD_JWT_SECRET must be set to a strong, non-placeholder "
                    f"secret (at least {MIN_JWT_SECRET_LENGTH} characters) in production."
                )
            if raw_secret:
                logger.warning(
                    "Rejected insecure/placeholder VALIGUARD_JWT_SECRET; using a "
                    "random per-process secret instead. Generate a strong secret "
                    "before production deployment."
                )
            else:
                logger.warning(
                    "VALIGUARD_JWT_SECRET not set; using a random per-process secret "
                    "(tokens invalidate on restart — set the env var in production)"
                )
            _jwt_secret = secrets.token_hex(32)
    return _jwt_secret


def get_operator_wallets() -> Set[str]:
    """Return normalized lowercase wallet addresses configured as operators."""
    raw = os.getenv("VALIGUARD_OPERATOR_WALLETS", "")
    return {
        item.strip().lower()
        for item in raw.split(",")
        if item.strip()
    }


def is_operator_address(address: Optional[str]) -> bool:
    """
    Determine whether an authenticated wallet has operator privileges.

    When VALIGUARD_OPERATOR_WALLETS is populated, only listed wallets qualify.
    When unset, strict/production mode fails closed while local dev/test allows
    any verified wallet so existing local and automated workflows continue.
    """
    if not address or not isinstance(address, str):
        return False
    normalized = address.strip().lower()
    if not normalized:
        return False

    allowed = get_operator_wallets()
    if allowed:
        return normalized in allowed

    strict = os.getenv("VALIGUARD_REQUIRE_OPERATOR_ALLOWLIST", "").strip().lower() in {
        "1", "true", "yes"
    }
    if strict or _is_production():
        return False
    return True


def create_token(address: str) -> str:
    """Issue a JWT for a verified wallet address (24h expiry)."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": address.lower(),
        "iss": JWT_ISSUER,
        "iat": now,
        "exp": now + timedelta(seconds=JWT_TTL_SECONDS),
    }
    return jwt.encode(payload, get_jwt_secret(), algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> Optional[Dict]:
    """
    Decode and verify a JWT.

    Returns:
        Payload dict if valid, else None.
    """
    try:
        return jwt.decode(
            token, get_jwt_secret(), algorithms=[JWT_ALGORITHM], issuer=JWT_ISSUER
        )
    except jwt.ExpiredSignatureError:
        logger.info("Rejected expired JWT")
        return None
    except jwt.InvalidTokenError as e:
        logger.info("Rejected invalid JWT: %s", e)
        return None


def extract_bearer_token() -> Optional[str]:
    """Pull the Bearer token from the Authorization header, if present."""
    header = request.headers.get("Authorization", "")
    if header.startswith("Bearer "):
        token = header.split(" ", 1)[1].strip()
        return token or None
    return None


def require_auth(f):
    """
    Decorator enforcing JWT auth on secure telemetry endpoints.

    On success, injects `g.wallet_address` (lowercase) for the handler.
    Returns 401 with a machine-readable code otherwise.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = extract_bearer_token()
        if not token:
            return jsonify({
                "success": False,
                "error": "Missing bearer token",
                "code": "AUTH_REQUIRED",
            }), 401
        payload = decode_token(token)
        if payload is None:
            return jsonify({
                "success": False,
                "error": "Invalid or expired token",
                "code": "AUTH_INVALID_TOKEN",
            }), 401
        g.wallet_address = payload.get("sub")
        return f(*args, **kwargs)

    return decorated_function


def require_operator(f):
    """
    Decorator enforcing operator authorization for alert resolution actions.

    Must be paired with @require_auth (also checks Bearer token defensively if
    used standalone). Returns 403 OPERATOR_REQUIRED when unauthorized.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        address = getattr(g, "wallet_address", None)
        if not address:
            token = extract_bearer_token()
            payload = decode_token(token) if token else None
            if payload is None:
                return jsonify({
                    "success": False,
                    "error": "Invalid or expired token",
                    "code": "AUTH_INVALID_TOKEN",
                }), 401
            address = payload.get("sub")
            g.wallet_address = address

        if not is_operator_address(address):
            logger.warning("Rejected non-operator action from wallet %s", address)
            return jsonify({
                "success": False,
                "error": "Operator wallet authorization required",
                "code": "OPERATOR_REQUIRED",
            }), 403
        return f(*args, **kwargs)

    return decorated_function
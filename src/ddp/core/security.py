"""Masking, secret sealing, and safe evidence helpers."""

from __future__ import annotations

import base64
import hashlib
import re
from functools import lru_cache
from typing import Any

from cryptography.fernet import Fernet, InvalidToken

_SECRET_FIELD_NAMES = frozenset(
    {"password", "private_key", "secret", "token", "api_key", "passwd"}
)


def mask_pan(value: str) -> str:
    cleaned = value.strip().upper()
    if len(cleaned) != 10:
        return "**********"
    return f"{cleaned[:5]}****{cleaned[-1]}"


def mask_aadhaar(value: str) -> str:
    digits = re.sub(r"\D", "", value)
    if len(digits) != 12:
        return "**** **** ****"
    return f"**** **** {digits[-4:]}"


def mask_by_type(detector_type: str, value: str) -> str:
    if detector_type.upper() == "PAN":
        return mask_pan(value)
    if detector_type.upper() == "AADHAAR":
        return mask_aadhaar(value)
    return "****"


def is_secret_field(name: str) -> bool:
    key = (name or "").lower()
    return key in _SECRET_FIELD_NAMES or key.endswith("_password")


@lru_cache
def _fernet() -> Fernet:
    from ddp.core.config import settings

    material = (settings.ddp_secret_key or "").strip()
    if not material:
        # Dev fallback only — set DDP_SECRET_KEY for any shared/demo/prod environment.
        material = f"ddp-dev::{settings.postgres_password}::{settings.app_name}"
    digest = hashlib.sha256(material.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def seal_secret(value: str) -> str:
    if not value:
        return value
    if value.startswith("enc:"):
        return value
    token = _fernet().encrypt(value.encode("utf-8")).decode("ascii")
    return f"enc:{token}"


def reveal_secret(value: str) -> str:
    if not value or not value.startswith("enc:"):
        return value
    try:
        return _fernet().decrypt(value[4:].encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError) as exc:
        raise ValueError("unable to decrypt stored secret") from exc


def seal_connection_secrets(config: dict[str, Any] | None) -> dict[str, Any]:
    sealed: dict[str, Any] = {}
    for key, value in (config or {}).items():
        if is_secret_field(key) and isinstance(value, str) and value:
            sealed[key] = seal_secret(value)
        else:
            sealed[key] = value
    return sealed


def reveal_connection_secrets(config: dict[str, Any] | None) -> dict[str, Any]:
    revealed: dict[str, Any] = {}
    for key, value in (config or {}).items():
        if is_secret_field(key) and isinstance(value, str):
            revealed[key] = reveal_secret(value)
        else:
            revealed[key] = value
    return revealed

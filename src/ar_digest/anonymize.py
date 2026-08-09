"""Pseudonymization helpers."""

from __future__ import annotations

import hashlib
import hmac
from typing import Protocol


class IdentityMasker(Protocol):
    """Injectable identity-masking contract."""

    def mask(self, customer_id: str, customer_name: str) -> str:
        """Return a display-safe label for a customer."""
        ...


class HmacAnonymizer:
    """Create stable pseudonyms without retaining source identifiers."""

    _DEMO_KEY = b"ar-digest-public-demo-key-not-for-production"

    def __init__(
        self,
        key: str | bytes | None = None,
        *,
        prefix: str = "Cliente",
        token_length: int = 10,
    ) -> None:
        raw_key = self._DEMO_KEY if key is None else key
        if isinstance(raw_key, str):
            raw_key = raw_key.encode("utf-8")
        if not raw_key:
            raise ValueError("anonymization key must not be empty")
        if not 6 <= token_length <= 64:
            raise ValueError("token_length must be between 6 and 64")
        self._key = bytes(raw_key)
        self._prefix = prefix.strip() or "Cliente"
        self._token_length = token_length

    @property
    def uses_demo_key(self) -> bool:
        return hmac.compare_digest(self._key, self._DEMO_KEY)

    def mask(self, customer_id: str, customer_name: str) -> str:
        del customer_name  # Deliberately excluded from the digest pseudonym.
        digest = hmac.new(
            self._key,
            customer_id.strip().encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()[: self._token_length].upper()
        return f"{self._prefix} {digest}"


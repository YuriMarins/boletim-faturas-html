"""Immutable domain models used by the digest core."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation


def _required_text(value: str, field_name: str) -> str:
    normalized = str(value).strip()
    if not normalized:
        raise ValueError(f"{field_name} must not be empty")
    return normalized


@dataclass(frozen=True, slots=True)
class Invoice:
    """A normalized input record.

    Customer and invoice identifiers are accepted by the core but never copied
    into an anonymized report.
    """

    invoice_id: str
    issued_on: date
    customer_id: str
    customer_name: str
    category: str
    status: str
    amount: Decimal
    currency: str = "BRL"

    def __post_init__(self) -> None:
        object.__setattr__(self, "invoice_id", _required_text(self.invoice_id, "invoice_id"))
        object.__setattr__(self, "customer_id", _required_text(self.customer_id, "customer_id"))
        object.__setattr__(self, "customer_name", _required_text(self.customer_name, "customer_name"))
        object.__setattr__(self, "category", _required_text(self.category, "category"))
        object.__setattr__(self, "status", _required_text(self.status, "status").lower())
        object.__setattr__(self, "currency", _required_text(self.currency, "currency").upper())
        if not isinstance(self.issued_on, date):
            raise TypeError("issued_on must be a datetime.date")
        try:
            amount = self.amount if isinstance(self.amount, Decimal) else Decimal(str(self.amount))
        except (InvalidOperation, ValueError) as exc:
            raise ValueError("amount must be a valid decimal") from exc
        if not amount.is_finite():
            raise ValueError("amount must be finite")
        object.__setattr__(self, "amount", amount)


@dataclass(frozen=True, slots=True)
class DigestLine:
    """One customer aggregate shown in a digest."""

    label: str
    invoice_count: int
    total_amount: Decimal
    categories: tuple[str, ...]
    statuses: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class DigestReport:
    """An immutable, renderer-agnostic weekly report."""

    period_start: date
    period_end: date
    currency: str
    input_count: int
    matched_count: int
    group_count: int
    hidden_group_count: int
    total_amount: Decimal
    lines: tuple[DigestLine, ...]
    anonymized: bool


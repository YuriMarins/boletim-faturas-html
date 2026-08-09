"""Pure filtering and aggregation logic."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Iterable

from .anonymize import HmacAnonymizer, IdentityMasker
from .dates import WeekWindow
from .models import DigestLine, DigestReport, Invoice
from .repository import InvoiceRepository


class MixedCurrencyError(ValueError):
    """Raised when a report would incorrectly add unlike currencies."""


def _normalize_set(values: Iterable[str]) -> frozenset[str]:
    return frozenset(str(value).strip().lower() for value in values if str(value).strip())


@dataclass(frozen=True, slots=True)
class DigestFilters:
    """Optional filters applied before grouping."""

    statuses: frozenset[str] = frozenset()
    categories: frozenset[str] = frozenset()
    currency: str | None = None
    minimum_amount: Decimal | None = None
    maximum_amount: Decimal | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "statuses", _normalize_set(self.statuses))
        object.__setattr__(self, "categories", _normalize_set(self.categories))
        if self.currency is not None:
            currency = self.currency.strip().upper()
            if not currency:
                raise ValueError("currency must not be blank")
            object.__setattr__(self, "currency", currency)
        for field_name in ("minimum_amount", "maximum_amount"):
            value = getattr(self, field_name)
            if value is not None and not isinstance(value, Decimal):
                object.__setattr__(self, field_name, Decimal(str(value)))
        if (
            self.minimum_amount is not None
            and self.maximum_amount is not None
            and self.minimum_amount > self.maximum_amount
        ):
            raise ValueError("minimum_amount must not exceed maximum_amount")

    def matches(self, invoice: Invoice) -> bool:
        if self.statuses and invoice.status.lower() not in self.statuses:
            return False
        if self.categories and invoice.category.lower() not in self.categories:
            return False
        if self.currency and invoice.currency != self.currency:
            return False
        if self.minimum_amount is not None and invoice.amount < self.minimum_amount:
            return False
        if self.maximum_amount is not None and invoice.amount > self.maximum_amount:
            return False
        return True


@dataclass(slots=True)
class _Bucket:
    customer_name: str
    invoice_count: int
    total_amount: Decimal
    categories: set[str]
    statuses: set[str]


def build_digest(
    invoices: Iterable[Invoice],
    window: WeekWindow,
    *,
    filters: DigestFilters | None = None,
    top_n: int = 10,
    anonymize: bool = True,
    anonymizer: IdentityMasker | None = None,
) -> DigestReport:
    """Build a digest without performing I/O or mutating input records."""

    if top_n < 1:
        raise ValueError("top_n must be at least 1")
    selected_filters = filters or DigestFilters()
    selected_anonymizer = anonymizer or HmacAnonymizer()
    records = tuple(invoices)
    matched = tuple(
        invoice
        for invoice in records
        if window.contains(invoice.issued_on) and selected_filters.matches(invoice)
    )

    currencies = {invoice.currency for invoice in matched}
    if len(currencies) > 1:
        raise MixedCurrencyError(
            "multiple currencies matched; set DigestFilters(currency=...) before aggregating"
        )
    currency = next(iter(currencies), selected_filters.currency or "N/A")

    buckets: dict[str, _Bucket] = {}
    for invoice in matched:
        bucket = buckets.get(invoice.customer_id)
        if bucket is None:
            bucket = _Bucket(
                customer_name=invoice.customer_name,
                invoice_count=0,
                total_amount=Decimal("0"),
                categories=set(),
                statuses=set(),
            )
            buckets[invoice.customer_id] = bucket
        bucket.invoice_count += 1
        bucket.total_amount += invoice.amount
        bucket.categories.add(invoice.category)
        bucket.statuses.add(invoice.status)

    lines: list[DigestLine] = []
    for customer_id, bucket in buckets.items():
        label = (
            selected_anonymizer.mask(customer_id, bucket.customer_name)
            if anonymize
            else bucket.customer_name
        )
        lines.append(
            DigestLine(
                label=label,
                invoice_count=bucket.invoice_count,
                total_amount=bucket.total_amount,
                categories=tuple(sorted(bucket.categories, key=str.casefold)),
                statuses=tuple(sorted(bucket.statuses, key=str.casefold)),
            )
        )

    lines.sort(key=lambda item: (-item.total_amount, -item.invoice_count, item.label.casefold()))
    visible_lines = tuple(lines[:top_n])
    total_amount = sum((invoice.amount for invoice in matched), Decimal("0"))
    return DigestReport(
        period_start=window.start,
        period_end=window.end,
        currency=currency,
        input_count=len(records),
        matched_count=len(matched),
        group_count=len(lines),
        hidden_group_count=max(0, len(lines) - len(visible_lines)),
        total_amount=total_amount,
        lines=visible_lines,
        anonymized=anonymize,
    )


def build_digest_from_repository(
    repository: InvoiceRepository,
    window: WeekWindow,
    *,
    filters: DigestFilters | None = None,
    top_n: int = 10,
    anonymize: bool = True,
    anonymizer: IdentityMasker | None = None,
) -> DigestReport:
    """Thin application service that keeps repository access injectable."""

    return build_digest(
        repository.fetch(window),
        window,
        filters=filters,
        top_n=top_n,
        anonymize=anonymize,
        anonymizer=anonymizer,
    )

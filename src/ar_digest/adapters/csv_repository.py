"""Standard-library CSV repository used by the demo CLI."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Iterable

from ..dates import WeekWindow
from ..models import Invoice


class CsvSchemaError(ValueError):
    """Raised when required columns are absent."""


class CsvRowError(ValueError):
    """Raised with a row number, never with the source row contents."""


@dataclass(frozen=True, slots=True)
class CsvFieldMapping:
    invoice_id: str = "invoice_id"
    issued_on: str = "issued_on"
    customer_id: str = "customer_id"
    customer_name: str = "customer_name"
    category: str = "category"
    status: str = "status"
    amount: str = "amount"
    currency: str = "currency"

    def required_columns(self) -> tuple[str, ...]:
        return (
            self.invoice_id,
            self.issued_on,
            self.customer_id,
            self.customer_name,
            self.category,
            self.status,
            self.amount,
            self.currency,
        )


class CsvInvoiceRepository:
    """Read normalized invoices from a local CSV file.

    The field mapping is configurable and no global configuration is read.
    """

    def __init__(
        self,
        path: str | Path,
        *,
        mapping: CsvFieldMapping | None = None,
        encoding: str = "utf-8-sig",
    ) -> None:
        self._path = Path(path)
        self._mapping = mapping or CsvFieldMapping()
        self._encoding = encoding

    def fetch(self, window: WeekWindow) -> Iterable[Invoice]:
        with self._path.open("r", encoding=self._encoding, newline="") as stream:
            reader = csv.DictReader(stream)
            if reader.fieldnames is None:
                raise CsvSchemaError("CSV header is missing")
            missing = sorted(set(self._mapping.required_columns()) - set(reader.fieldnames))
            if missing:
                raise CsvSchemaError("missing required CSV columns: " + ", ".join(missing))
            for row_number, row in enumerate(reader, start=2):
                try:
                    issued_on = date.fromisoformat(row[self._mapping.issued_on].strip())
                except (AttributeError, TypeError, ValueError) as exc:
                    raise CsvRowError(f"row {row_number}: issued_on must use YYYY-MM-DD") from exc
                if not window.contains(issued_on):
                    continue
                try:
                    amount = Decimal(row[self._mapping.amount].strip())
                except (AttributeError, TypeError, InvalidOperation) as exc:
                    raise CsvRowError(f"row {row_number}: amount must be a decimal") from exc
                try:
                    yield Invoice(
                        invoice_id=row[self._mapping.invoice_id],
                        issued_on=issued_on,
                        customer_id=row[self._mapping.customer_id],
                        customer_name=row[self._mapping.customer_name],
                        category=row[self._mapping.category],
                        status=row[self._mapping.status],
                        amount=amount,
                        currency=row[self._mapping.currency],
                    )
                except (TypeError, ValueError) as exc:
                    raise CsvRowError(f"row {row_number}: invalid invoice field") from exc


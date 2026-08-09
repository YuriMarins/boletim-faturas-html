"""Repository boundary for injecting any data source."""

from __future__ import annotations

from typing import Iterable, Protocol

from .dates import WeekWindow
from .models import Invoice


class InvoiceRepository(Protocol):
    """Minimal source interface expected by the application service."""

    def fetch(self, window: WeekWindow) -> Iterable[Invoice]:
        """Yield invoices that may belong to ``window``."""
        ...


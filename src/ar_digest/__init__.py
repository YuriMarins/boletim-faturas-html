"""Privacy-first weekly invoice digest.

Importing this package performs no I/O and does not configure logging.
"""

from .anonymize import HmacAnonymizer, IdentityMasker
from .core import DigestFilters, MixedCurrencyError, build_digest, build_digest_from_repository
from .dates import WeekWindow, weekly_window
from .models import DigestLine, DigestReport, Invoice
from .repository import InvoiceRepository

__all__ = [
    "DigestFilters",
    "DigestLine",
    "DigestReport",
    "HmacAnonymizer",
    "IdentityMasker",
    "Invoice",
    "InvoiceRepository",
    "MixedCurrencyError",
    "WeekWindow",
    "build_digest",
    "build_digest_from_repository",
    "weekly_window",
]

__version__ = "0.1.0"


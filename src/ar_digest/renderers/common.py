"""Formatting shared by renderers."""

from __future__ import annotations

from datetime import date
from decimal import Decimal, ROUND_HALF_UP


_MONTHS_PT_BR = (
    "jan",
    "fev",
    "mar",
    "abr",
    "mai",
    "jun",
    "jul",
    "ago",
    "set",
    "out",
    "nov",
    "dez",
)


def format_period(start: date, end: date) -> str:
    if start.year == end.year:
        return f"{start.day:02d} {_MONTHS_PT_BR[start.month - 1]} a {end.day:02d} {_MONTHS_PT_BR[end.month - 1]} {end.year}"
    return (
        f"{start.day:02d} {_MONTHS_PT_BR[start.month - 1]} {start.year} a "
        f"{end.day:02d} {_MONTHS_PT_BR[end.month - 1]} {end.year}"
    )


def format_money(value: Decimal, currency: str) -> str:
    rounded = value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    western = f"{rounded:,.2f}"
    localized = western.replace(",", "_").replace(".", ",").replace("_", ".")
    return f"{currency} {localized}"


"""Minimal synthetic example of repository injection; no external I/O."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ar_digest import Invoice, WeekWindow, build_digest_from_repository  # noqa: E402
from ar_digest.renderers import render_json  # noqa: E402


class SyntheticRepository:
    def fetch(self, window: WeekWindow):
        records = (
            Invoice(
                invoice_id="SYNTH-INV-01",
                issued_on=date(2026, 7, 28),
                customer_id="SYNTH-CUSTOMER-01",
                customer_name="Cliente Inteiramente Sintetico",
                category="Demo",
                status="paid",
                amount=Decimal("123.45"),
                currency="BRL",
            ),
        )
        return (record for record in records if window.contains(record.issued_on))


if __name__ == "__main__":
    demo_window = WeekWindow(date(2026, 7, 27), date(2026, 8, 2))
    print(render_json(build_digest_from_repository(SyntheticRepository(), demo_window)))


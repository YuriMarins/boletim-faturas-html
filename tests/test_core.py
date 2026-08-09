from datetime import date
from decimal import Decimal
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ar_digest import Invoice, WeekWindow  # noqa: E402
from ar_digest.core import DigestFilters, MixedCurrencyError, build_digest  # noqa: E402


WINDOW = WeekWindow(date(2026, 7, 27), date(2026, 8, 2))


def invoice(identifier, customer_id, name, amount, *, status="paid", category="Demo", currency="BRL", day=28):
    return Invoice(
        invoice_id=identifier,
        issued_on=date(2026, 7, day),
        customer_id=customer_id,
        customer_name=name,
        category=category,
        status=status,
        amount=Decimal(amount),
        currency=currency,
    )


class FixedMasker:
    def mask(self, customer_id, customer_name):
        return "Mascara-" + customer_id[-1]


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.records = (
            invoice("SYN-I1", "SYN-C1", "Nome Sintetico Um", "100.00", category="Plano"),
            invoice("SYN-I2", "SYN-C1", "Nome Sintetico Um", "50.00", category="Uso"),
            invoice("SYN-I3", "SYN-C2", "Nome Sintetico Dois", "300.00", status="pending"),
            invoice("SYN-I4", "SYN-C3", "Nome Sintetico Tres", "80.00"),
            Invoice("SYN-OUT", date(2026, 8, 3), "SYN-C4", "Fora da Janela", "Demo", "paid", Decimal("999")),
        )

    def test_filters_grouping_and_top_n(self):
        report = build_digest(
            self.records,
            WINDOW,
            filters=DigestFilters(statuses=frozenset({"PAID"}), minimum_amount=Decimal("50")),
            top_n=1,
            anonymizer=FixedMasker(),
        )
        self.assertEqual(report.matched_count, 3)
        self.assertEqual(report.group_count, 2)
        self.assertEqual(report.hidden_group_count, 1)
        self.assertEqual(report.total_amount, Decimal("230.00"))
        self.assertEqual(report.lines[0].label, "Mascara-1")
        self.assertEqual(report.lines[0].invoice_count, 2)
        self.assertEqual(report.lines[0].categories, ("Plano", "Uso"))

    def test_default_output_does_not_retain_source_identifiers_or_names(self):
        report = build_digest(self.records, WINDOW)
        rendered_model = repr(report)
        for sensitive in ("SYN-I1", "SYN-C1", "Nome Sintetico Um"):
            self.assertNotIn(sensitive, rendered_model)
        self.assertTrue(report.anonymized)
        self.assertTrue(all(line.label.startswith("Cliente ") for line in report.lines))

    def test_identity_reveal_is_explicit(self):
        report = build_digest(self.records[:1], WINDOW, anonymize=False)
        self.assertEqual(report.lines[0].label, "Nome Sintetico Um")
        self.assertFalse(report.anonymized)

    def test_mixed_currencies_are_rejected(self):
        records = self.records[:1] + (
            invoice("SYN-USD", "SYN-C9", "Nome USD Sintetico", "10", currency="USD"),
        )
        with self.assertRaises(MixedCurrencyError):
            build_digest(records, WINDOW)

    def test_empty_result_is_well_defined(self):
        report = build_digest([], WINDOW)
        self.assertEqual(report.currency, "N/A")
        self.assertEqual(report.total_amount, Decimal("0"))
        self.assertEqual(report.lines, ())


if __name__ == "__main__":
    unittest.main()


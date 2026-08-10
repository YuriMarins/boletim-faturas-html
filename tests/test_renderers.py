from datetime import date
from decimal import Decimal
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ar_digest import Invoice, WeekWindow, build_digest  # noqa: E402
from ar_digest.renderers import OptionalXlsxDependencyError, render_html, render_json, render_xlsx  # noqa: E402


WINDOW = WeekWindow(date(2026, 7, 27), date(2026, 8, 2))


def synthetic_invoice(name="Empresa Exemplo Sintetica", category="Plano"):
    return Invoice(
        invoice_id="SYN-INV-001",
        issued_on=date(2026, 7, 28),
        customer_id="SYN-CUST-001",
        customer_name=name,
        category=category,
        status="paid",
        amount=Decimal("1234.50"),
        currency="BRL",
    )


class RendererTests(unittest.TestCase):
    def test_html_is_complete_email_safe_and_escapes_content(self):
        report = build_digest(
            [synthetic_invoice("<script>alert('demo')</script>", "Plano & Demo")],
            WINDOW,
            anonymize=False,
        )
        output = render_html(report)
        self.assertIn("<!doctype html>", output.lower())
        self.assertIn('role="presentation"', output)
        self.assertNotIn("<script>", output)
        self.assertIn("&lt;script&gt;", output)
        self.assertIn("Plano &amp; Demo", output)
        self.assertNotIn("http://", output)
        self.assertNotIn("https://", output)
        self.assertNotIn("<link", output.casefold())
        self.assertNotIn("<iframe", output.casefold())
        self.assertNotIn("@import", output.casefold())
        self.assertNotIn("url(", output.casefold())
        self.assertNotIn("{{", output)

    def test_html_exposes_the_editorial_summary_without_source_identities(self):
        report = build_digest([synthetic_invoice()], WINDOW)
        output = render_html(report)

        self.assertIn("Boletim semanal", output)
        self.assertIn("Faturas e concentração", output)
        self.assertIn("27 jul a 02 ago 2026", output)
        self.assertIn("BRL 1.234,50", output)
        self.assertIn("Faturas selecionadas", output)
        self.assertIn("Clientes agrupados", output)
        self.assertIn("Identidades pseudonimizadas", output)
        self.assertIn("Plano", output)
        self.assertIn("Exibindo 1 grupos.", output)
        self.assertNotIn("SYN-INV-001", output)
        self.assertNotIn("SYN-CUST-001", output)
        self.assertNotIn("Empresa Exemplo Sintetica", output)

    def test_html_empty_state_matches_the_three_column_ranking(self):
        report = build_digest([], WINDOW)
        output = render_html(report)

        self.assertIn('colspan="3"', output)
        self.assertIn("Nenhuma fatura corresponde aos filtros deste período.", output)

    def test_json_is_valid_and_anonymized_by_default(self):
        report = build_digest([synthetic_invoice()], WINDOW)
        output = render_json(report)
        payload = json.loads(output)
        self.assertEqual(payload["schema_version"], "1.0")
        self.assertTrue(payload["summary"]["anonymized"])
        self.assertNotIn("SYN-INV-001", output)
        self.assertNotIn("SYN-CUST-001", output)
        self.assertNotIn("Empresa Exemplo Sintetica", output)

    def test_custom_template_receives_escaped_values(self):
        report = build_digest([synthetic_invoice("A & B")], WINDOW, anonymize=False)
        output = render_html(report, template="<h1>{{title}}</h1><div>{{rows}}</div>")
        self.assertIn("A &amp; B", output)

    def test_xlsx_is_valid_when_optional_dependency_is_available(self):
        report = build_digest([synthetic_invoice("=FORMULA")], WINDOW, anonymize=False)
        try:
            output = render_xlsx(report)
        except OptionalXlsxDependencyError:
            self.skipTest("openpyxl is not installed")
        from openpyxl import load_workbook

        workbook = load_workbook(BytesIO(output), read_only=True, data_only=False)
        try:
            sheet = workbook["Resumo semanal"]
            self.assertEqual(sheet["A1"].value, "Resumo semanal de faturas")
            self.assertEqual(sheet["A8"].value, "'=FORMULA")
            self.assertEqual(sheet["E8"].value, 1234.5)
        finally:
            workbook.close()


if __name__ == "__main__":
    unittest.main()

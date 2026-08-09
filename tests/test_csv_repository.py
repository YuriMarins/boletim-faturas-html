from datetime import date
from pathlib import Path
import sys
import unittest
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ar_digest.adapters import CsvFieldMapping, CsvInvoiceRepository, CsvRowError, CsvSchemaError  # noqa: E402
from ar_digest.dates import WeekWindow  # noqa: E402


WINDOW = WeekWindow(date(2026, 7, 27), date(2026, 8, 2))


class CsvRepositoryTests(unittest.TestCase):
    def _file(self, content):
        path = Path(__file__).resolve().parent / ".runtime" / f"synthetic-{uuid.uuid4().hex}.csv"
        path.write_text(content, encoding="utf-8")
        self.addCleanup(path.unlink, missing_ok=True)
        return path

    def test_reads_only_requested_window(self):
        path = self._file(
            "invoice_id,issued_on,customer_id,customer_name,category,status,amount,currency\n"
            "SYN-1,2026-07-28,SYN-C1,Nome Demo,Plano,paid,12.50,BRL\n"
            "SYN-2,2026-08-03,SYN-C2,Fora Demo,Plano,paid,not-even-parsed,BRL\n"
        )
        records = tuple(CsvInvoiceRepository(path).fetch(WINDOW))
        self.assertEqual(len(records), 1)
        self.assertEqual(str(records[0].amount), "12.50")

    def test_field_mapping_is_configurable(self):
        path = self._file(
            "id,data,cid,nome,tipo,situacao,valor,moeda\n"
            "SYN-1,2026-07-28,SYN-C1,Nome Demo,Plano,paid,12.50,BRL\n"
        )
        mapping = CsvFieldMapping(
            invoice_id="id", issued_on="data", customer_id="cid", customer_name="nome",
            category="tipo", status="situacao", amount="valor", currency="moeda",
        )
        self.assertEqual(len(tuple(CsvInvoiceRepository(path, mapping=mapping).fetch(WINDOW))), 1)

    def test_missing_columns_are_reported_without_rows(self):
        path = self._file("invoice_id,issued_on\nSYN-SECRET,2026-07-28\n")
        with self.assertRaises(CsvSchemaError) as context:
            tuple(CsvInvoiceRepository(path).fetch(WINDOW))
        self.assertNotIn("SYN-SECRET", str(context.exception))

    def test_invalid_value_is_not_echoed(self):
        path = self._file(
            "invoice_id,issued_on,customer_id,customer_name,category,status,amount,currency\n"
            "SYN-PRIVATE,2026-07-28,SYN-C1,Nome Privado,Plano,paid,VALOR-SECRETO,BRL\n"
        )
        with self.assertRaises(CsvRowError) as context:
            tuple(CsvInvoiceRepository(path).fetch(WINDOW))
        message = str(context.exception)
        self.assertIn("row 2", message)
        self.assertNotIn("VALOR-SECRETO", message)
        self.assertNotIn("Nome Privado", message)


if __name__ == "__main__":
    unittest.main()

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import sys
import unittest
import uuid
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ar_digest.cli import main  # noqa: E402


CSV = """invoice_id,issued_on,customer_id,customer_name,category,status,amount,currency
SYN-INV-001,2026-07-28,SYN-CUST-001,Empresa Sigilosa Sintetica,Plano,paid,123.45,BRL
SYN-INV-002,2026-07-29,SYN-CUST-002,Outra Empresa Sintetica,Uso,pending,99.00,BRL
"""


class CliTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parent / ".runtime"
        self.source = self.root / f"input-{uuid.uuid4().hex}.csv"
        self.source.write_text(CSV, encoding="utf-8")
        self.output = self.root
        self.generated = (
            self.output / "digest_2026-07-27_2026-08-02.html",
            self.output / "digest_2026-07-27_2026-08-02.json",
            self.output / "digest_2026-07-27_2026-08-02.xlsx",
        )
        for path in self.generated:
            path.unlink(missing_ok=True)
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        self.source.unlink(missing_ok=True)
        for path in self.generated:
            path.unlink(missing_ok=True)

    def _arguments(self):
        return [
            "--input", str(self.source),
            "--output-dir", str(self.output),
            "--reference-date", "2026-08-05",
            "--week-offset", "-1",
        ]

    def test_default_formats_are_generated_without_source_identity(self):
        stdout = StringIO()
        with patch.dict(os.environ, {"AR_DIGEST_ANONYMIZATION_KEY": "synthetic-test-key"}, clear=False):
            with redirect_stdout(stdout):
                result = main(self._arguments())
        self.assertEqual(result, 0)
        html_path = self.generated[0]
        json_path = self.generated[1]
        self.assertTrue(html_path.is_file())
        self.assertTrue(json_path.is_file())
        combined = html_path.read_text(encoding="utf-8") + json_path.read_text(encoding="utf-8")
        self.assertNotIn("SYN-INV-001", combined)
        self.assertNotIn("SYN-CUST-001", combined)
        self.assertNotIn("Empresa Sigilosa Sintetica", combined)
        self.assertNotIn("Empresa Sigilosa Sintetica", stdout.getvalue())
        self.assertTrue(json.loads(json_path.read_text(encoding="utf-8"))["summary"]["anonymized"])

    def test_existing_output_requires_force(self):
        with redirect_stdout(StringIO()):
            main(self._arguments())
        stderr = StringIO()
        with self.assertRaises(SystemExit) as context, redirect_stderr(stderr):
            main(self._arguments())
        self.assertEqual(context.exception.code, 2)
        self.assertIn("--force", stderr.getvalue())

    def test_filter_flags_reach_core(self):
        arguments = self._arguments() + ["--status", "paid", "--top", "1", "--format", "json"]
        with redirect_stdout(StringIO()):
            main(arguments)
        path = self.generated[1]
        payload = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(payload["summary"]["matched_count"], 1)
        self.assertEqual(len(payload["top_groups"]), 1)


if __name__ == "__main__":
    unittest.main()

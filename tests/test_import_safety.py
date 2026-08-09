import os
from pathlib import Path
import subprocess
import sys
import unittest


class ImportSafetyTests(unittest.TestCase):
    def test_import_has_no_stdout_stderr_or_filesystem_side_effect(self):
        project = Path(__file__).resolve().parents[1]
        directory = Path(__file__).resolve().parent / ".runtime"
        environment = os.environ.copy()
        environment["PYTHONPATH"] = str(project / "src")
        before = set(directory.iterdir())
        result = subprocess.run(
            [sys.executable, "-c", "import ar_digest"],
            cwd=directory,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )
        after = set(directory.iterdir())
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "")
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()

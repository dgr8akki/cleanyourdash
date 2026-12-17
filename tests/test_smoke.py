"""M0: the entry point exists and answers --help."""
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DASH = os.path.join(ROOT, "tools", "dash.py")


class SmokeTest(unittest.TestCase):
    def test_help_exits_zero(self):
        result = subprocess.run(
            [sys.executable, DASH, "--help"], capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("cleanyourdash", result.stdout)


if __name__ == "__main__":
    unittest.main()

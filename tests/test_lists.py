"""M4: unit lists."""
import unittest

import support  # noqa: F401  (puts tools/ on the path)

from dashlib import lists
from dashlib.errors import DashError


class ListTest(unittest.TestCase):
    def test_parses_packages_keeps_and_comments(self):
        parsed = lists.parse_text(
            "# header\n\ncom.example.a   # what it is; evidence: x\n#keep com.example.b  # firmware updates\n"
            "com.example.c\n"
        )
        self.assertEqual(parsed.packages, ["com.example.a", "com.example.c"])
        self.assertEqual(parsed.keep, ["com.example.b"])
        self.assertEqual(parsed.comments["com.example.a"], "what it is; evidence: x")
        self.assertEqual(parsed.missing_comments, ["com.example.c"])

    def test_keep_wins_over_a_listed_line(self):
        parsed = lists.parse_text("com.example.a  # x\n#keep com.example.a  # y\n")
        self.assertEqual(parsed.packages, [])
        self.assertEqual(parsed.keep, ["com.example.a"])

    def test_a_malformed_line_is_a_usage_error(self):
        for bad in ("com.example.a com.example.b  # two", "com.example.*  # wildcard", "rm -rf  # no"):
            with self.assertRaises(DashError) as caught:
                lists.parse_text(bad + "\n")
            self.assertEqual(caught.exception.code, 64)


if __name__ == "__main__":
    unittest.main()

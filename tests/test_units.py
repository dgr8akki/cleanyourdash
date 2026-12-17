"""M8: the unit library and the files people read."""
import json
import os
import re
import unittest

from support import ROOT, read_text

from dashlib import classify, lists, report, sanitise

UNITS = os.path.join(ROOT, "units")


def unit_folders():
    return sorted(
        os.path.join(UNITS, name) for name in os.listdir(UNITS)
        if os.path.isdir(os.path.join(UNITS, name))
    )


class UnitRecordTest(unittest.TestCase):
    def test_every_unit_has_its_three_files(self):
        for folder in unit_folders():
            for name in ("unit.json", "debloat.txt", "notes.md"):
                self.assertTrue(os.path.isfile(os.path.join(folder, name)), os.path.join(folder, name))

    def test_every_unit_json_matches_the_schema(self):
        for folder in unit_folders():
            with self.subTest(unit=os.path.basename(folder)):
                unit = json.loads(read_text(folder, "unit.json"))
                self.assertEqual(report.validate(unit), [])
                self.assertEqual(unit["id"], os.path.basename(folder))

    def test_every_list_parses_explains_each_line_and_holds_no_core_or_home_package(self):
        for folder in unit_folders():
            with self.subTest(unit=os.path.basename(folder)):
                unit = json.loads(read_text(folder, "unit.json"))
                text = read_text(folder, "debloat.txt")
                parsed = lists.parse_text(text)
                self.assertEqual(parsed.missing_comments, [])
                for name in parsed.keep:
                    self.assertIn(name, parsed.comments, "#keep %s needs a comment" % name)
                home = re.findall(r"^# Home: (\S+)", text, re.M)
                for name in parsed.packages:
                    got = classify.classify_one(name, unit["family"], home_owner=home[0] if home else None)
                    self.assertNotIn(got.cls, classify.NEVER, name)

    def test_no_ip_or_mac_address_under_units_or_docs(self):
        found = []
        for top in (UNITS, os.path.join(ROOT, "docs")):
            for folder, _, names in os.walk(top):
                for name in names:
                    path = os.path.join(folder, name)
                    for kind, value in sanitise.find(read_text(path)):
                        if kind in ("IP address", "MAC address"):
                            found.append("%s: %s" % (os.path.relpath(path, ROOT), value))
        self.assertEqual(found, [])

    def test_units_readme_equals_the_generated_table(self):
        self.assertEqual(read_text(UNITS, "README.md"), report.table())


class ReadmeTest(unittest.TestCase):
    def setUp(self):
        self.readme = read_text(ROOT, "README.md")

    def test_readme_lists_every_unit_from_the_records(self):
        rows = report.rows(prefix="units/")
        self.assertTrue(rows)
        for row in rows:
            self.assertIn(row, self.readme)

    def test_readme_says_how_the_project_is_built(self):
        self.assertIn(
            "cleanyourdash is written with Claude Code, an AI coding agent, and directed and "
            "reviewed by its maintainer.", " ".join(self.readme.split()),
        )


if __name__ == "__main__":
    unittest.main()

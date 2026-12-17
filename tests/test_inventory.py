"""M3: inventory."""
import json
import os
import unittest

from support import FakeUnit


class InventoryTest(unittest.TestCase):
    def setUp(self):
        self.unit = FakeUnit()

    def tearDown(self):
        self.unit.cleanup()

    def test_inventory_classifies_every_package_on_the_unit(self):
        result = self.unit.dash("inventory", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        classes = {p["package"]: p["class"] for p in report["packages"]}
        self.assertEqual(len(classes), len(self.unit.state()["packages"]))
        self.assertEqual(classes["com.android.systemui"], "core")
        self.assertEqual(classes["com.android.inputmethod.latin"], "core")
        self.assertEqual(classes["com.example.launcher"], "home")
        self.assertEqual(classes["com.syu.ms"], "vehicle")
        self.assertEqual(classes["com.example.radio"], "keyword")
        self.assertEqual(classes["com.example.carlink"], "link")
        self.assertEqual(classes["com.example.weather"], "unknown")
        self.assertEqual(report["family"], "fyt")

    def test_inventory_changes_nothing(self):
        before = self.unit.state()["packages"]
        self.unit.dash("inventory")
        self.assertEqual(self.unit.state()["packages"], before)

    def test_inventory_works_offline_from_a_backup(self):
        out = os.path.join(self.unit.dir, "b")
        self.unit.dash("backup", "--out", out)
        online = json.loads(self.unit.dash("inventory", "--json").stdout)
        offline = FakeUnit()
        offline.update(lambda s: s["faults"].update(drop_after=0))
        try:
            result = offline.dash("inventory", "--from", os.path.join(out, "packages.txt"), "--json")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout), online)
        finally:
            offline.cleanup()

    def test_inventory_from_a_bare_package_list(self):
        path = os.path.join(self.unit.dir, "list.txt")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("package:com.syu.ms\npackage:com.example.radio\npackage:android\n")
        result = self.unit.dash("inventory", "--from", path, "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["family"], "fyt")
        self.assertEqual({p["package"]: p["class"] for p in report["packages"]},
                         {"android": "core", "com.example.radio": "keyword", "com.syu.ms": "vehicle"})

    def test_text_output_groups_by_class(self):
        result = self.unit.dash("inventory")
        self.assertEqual(result.returncode, 0, result.stderr)
        for heading in ("core", "home", "vehicle", "keyword", "link", "unknown"):
            self.assertIn(heading, result.stdout)


if __name__ == "__main__":
    unittest.main()

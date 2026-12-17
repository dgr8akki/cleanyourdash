"""M6: report, the unit schema and the units table."""
import json
import os
import shutil
import tempfile
import unittest

from support import FakeUnit, read_text

from dashlib import report, sanitise

LEAKS = {
    "ro.serialno": "FAKESERIAL0001",
    "ro.boot.serialno": "FAKESERIAL0002",
    "ro.boot.wifimac": "02:00:5e:10:00:01",
    "persist.example.account": "owner@example.com",
    "persist.example.ssid": "Example Home WiFi",
}


class ReportTest(unittest.TestCase):
    def setUp(self):
        self.unit = FakeUnit()
        self.unit.update(lambda s: s["props"].update(LEAKS))
        self.unit.update(lambda s: s["settings"]["global"].update({"wifi_ssid": "Example Home WiFi"}))
        self.out = os.path.join(self.unit.dir, "draft", "unit.json")

    def tearDown(self):
        self.unit.cleanup()

    def run_report(self):
        result = self.unit.dash("report", "--out", self.out)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def test_writes_a_unit_json_draft_and_a_package_list(self):
        self.run_report()
        draft = json.loads(read_text(self.out))
        self.assertEqual(draft["family"], "fyt")
        self.assertEqual(draft["android"], "14")
        self.assertEqual(draft["sdk"], 34)
        self.assertEqual(draft["build"], "UP1A.231005.007")
        self.assertEqual(draft["screen"], "1280x720")
        self.assertEqual(draft["checks"], {})
        packages = read_text(os.path.dirname(self.out), "packages.txt")
        self.assertIn("com.example.appstore\n", packages)

    def test_output_contains_no_identifiers(self):
        result = self.run_report()
        folder = os.path.dirname(self.out)
        texts = [result.stdout] + [read_text(folder, name) for name in os.listdir(folder)]
        for text in texts:
            for value in list(LEAKS.values()) + ["192.0.2.10", "0123456789abcdef", "Example Head Unit"]:
                self.assertNotIn(value, text)
            self.assertEqual(sanitise.find(text, allow_documentation=False), [])

    def test_draft_validates_against_the_unit_schema(self):
        self.run_report()
        draft = json.loads(read_text(self.out))
        self.assertEqual(report.validate(draft, draft=True), [])

    def test_true_android_version_in_the_draft(self):
        unit = FakeUnit("fyt-android8-claims13")
        try:
            out = os.path.join(unit.dir, "unit.json")
            self.assertEqual(unit.dash("report", "--out", out).returncode, 0)
            self.assertEqual(json.loads(read_text(out))["android"], "8.1")
        finally:
            unit.cleanup()


class SchemaTest(unittest.TestCase):
    GOOD = {
        "schema": 1, "id": "fyt-uis7865-toyota-chr", "family": "fyt", "chip": "UIS7865",
        "android": "14", "sdk": 34, "build": "UP1A.231005.007", "mcu": "NOR_53_FYT",
        "screen": "1280x720", "car": "Toyota C-HR", "projection": "CarPlay through Car Link 2.0",
        "checks": {"reverse_camera": {"result": "pass", "date": "2026-01-01"}},
    }

    def test_a_good_record_passes(self):
        self.assertEqual(report.validate(dict(self.GOOD)), [])

    def test_each_problem_is_reported(self):
        cases = {
            "schema": 2, "id": "Bad Id", "family": "unknown", "sdk": "34", "screen": "big",
            "android": "", "checks": {"reverse_camera": {"result": "ok", "date": "2026-01-01"}},
        }
        for key, value in cases.items():
            bad = dict(self.GOOD)
            bad[key] = value
            self.assertTrue(report.validate(bad), key)
        bad = dict(self.GOOD)
        bad["checks"] = {"warp_drive": {"result": "pass", "date": "2026-01-01"}}
        self.assertTrue(report.validate(bad))
        bad = dict(self.GOOD)
        bad["serial"] = "x"
        self.assertTrue(report.validate(bad))
        bad = dict(self.GOOD)
        del bad["car"]
        self.assertTrue(report.validate(bad))

    def test_empty_fields_are_allowed_only_in_a_draft(self):
        draft = dict(self.GOOD, chip="", mcu="", car="", projection="")
        self.assertEqual(report.validate(draft, draft=True), [])
        self.assertTrue(report.validate(draft))


class TableTest(unittest.TestCase):
    def test_table_lists_every_unit(self):
        folder = tempfile.mkdtemp()
        try:
            for unit_id, car in (("fyt-uis7865-toyota-chr", "Toyota C-HR"), ("mtc-px6-example-car", "Example car")):
                os.makedirs(os.path.join(folder, unit_id))
                record = dict(SchemaTest.GOOD, id=unit_id, car=car)
                with open(os.path.join(folder, unit_id, "unit.json"), "w", encoding="utf-8") as handle:
                    json.dump(record, handle)
            table = report.table(folder)
            self.assertIn("| [fyt-uis7865-toyota-chr](fyt-uis7865-toyota-chr/) |", table)
            self.assertIn("Example car", table)
            self.assertIn("1 of 7 passed", table)
            self.assertLess(table.index("fyt-uis7865"), table.index("mtc-px6"))
        finally:
            shutil.rmtree(folder)


if __name__ == "__main__":
    unittest.main()

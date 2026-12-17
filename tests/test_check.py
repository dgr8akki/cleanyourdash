"""M5: check, for use after a firmware update."""
import unittest

from support import SEVEN, FakeUnit, changes, load_record, write_list

from dashlib import adb


class CheckTest(unittest.TestCase):
    def setUp(self):
        self.unit = FakeUnit()
        self.path = write_list(self.unit.dir, SEVEN[:3])
        result = self.unit.dash("apply", self.path, "--parked")
        self.assertEqual(result.returncode, 0, result.stderr)

    def tearDown(self):
        self.unit.cleanup()

    def reboot(self):
        adb.Adb(env=self.unit.env()).shell("reboot")

    def test_check_passes_when_the_unit_matches(self):
        result = self.unit.dash("check", self.path)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("matches", result.stdout)

    def test_check_reports_packages_that_came_back_after_a_restart(self):
        self.unit.update(lambda s: s["faults"].update(reenable_on_reboot=["com.example.weather"]))
        self.reboot()
        before = len(changes(self.unit))
        result = self.unit.dash("check", self.path)
        self.assertEqual(result.returncode, 3)
        self.assertIn("com.example.weather", result.stdout)
        self.assertNotIn("com.example.appstore", result.stdout.split("came back")[-1])
        self.assertEqual(len(changes(self.unit)), before)
        self.assertTrue(self.unit.enabled("com.example.weather"))

    def test_check_names_list_packages_not_applied_yet(self):
        longer = write_list(self.unit.dir, SEVEN[:4], name="longer.txt")
        result = self.unit.dash("check", longer)
        self.assertIn("com.example.logcollector", result.stdout)

    def test_fix_needs_parked(self):
        self.unit.update(lambda s: s["faults"].update(reenable_on_reboot=["com.example.weather"]))
        self.reboot()
        result = self.unit.dash("check", self.path, "--fix")
        self.assertEqual(result.returncode, 1)
        self.assertIn("--parked", result.stderr)
        self.assertTrue(self.unit.enabled("com.example.weather"))

    def test_fix_disables_what_came_back_and_only_that(self):
        longer = write_list(self.unit.dir, SEVEN, name="longer.txt")
        self.unit.update(lambda s: s["faults"].update(reenable_on_reboot=["com.example.weather"]))
        self.reboot()
        result = self.unit.dash("check", longer, "--fix", "--parked")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.unit.enabled("com.example.weather"))
        self.assertTrue(self.unit.enabled("com.example.logcollector"))
        record = load_record(self.unit)
        packages = [e["package"] for e in record["applied"]]
        self.assertEqual(sorted(packages), sorted(set(packages)))
        weather = [e for e in record["applied"] if e["package"] == "com.example.weather"][0]
        self.assertEqual(weather["batch"], 2)

    def test_fix_goes_through_the_same_guard_as_apply(self):
        bad = write_list(self.unit.dir, SEVEN[:3] + ["com.android.systemui"], name="bad.txt")
        self.unit.update(lambda s: s["faults"].update(reenable_on_reboot=["com.example.weather"]))
        self.reboot()
        before = len(changes(self.unit))
        result = self.unit.dash("check", bad, "--fix", "--parked")
        self.assertEqual(result.returncode, 1)
        self.assertIn("com.android.systemui", result.stderr)
        self.assertEqual(len(changes(self.unit)), before)


if __name__ == "__main__":
    unittest.main()

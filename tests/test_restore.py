"""M5: restore and restore-script."""
import os
import unittest

from support import SEVEN, FakeUnit, changes, load_record, read_text, record_path, write_list


class RestoreTest(unittest.TestCase):
    def setUp(self):
        self.unit = FakeUnit()
        self.path = write_list(self.unit.dir, SEVEN)

    def tearDown(self):
        self.unit.cleanup()

    def apply_all(self):
        for _ in range(2):
            result = self.unit.dash("apply", self.path, "--parked")
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.unit.disabled_set(), set(SEVEN) | {"com.example.demo.mode"})

    def enables(self):
        return [w[4] for w in changes(self.unit) if w[:2] == ["pm", "enable"]]

    def test_restore_enables_everything_apply_disabled(self):
        self.apply_all()
        result = self.unit.dash("restore")
        self.assertEqual(result.returncode, 0, result.stderr)
        for name in SEVEN:
            self.assertTrue(self.unit.enabled(name), name)
        self.assertEqual(sorted(self.enables()), sorted(SEVEN))
        self.assertIn(["pm", "list", "packages", "-e"], self.unit.shell_log())

    def test_restore_leaves_packages_that_were_disabled_beforehand(self):
        self.apply_all()
        self.unit.dash("restore")
        self.assertFalse(self.unit.enabled("com.example.demo.mode"))
        self.assertNotIn("com.example.demo.mode", self.enables())

    def test_a_package_disabled_beforehand_is_never_enabled_even_when_named(self):
        self.apply_all()
        result = self.unit.dash("restore", "--package", "com.example.demo.mode")
        self.assertEqual(result.returncode, 1)
        self.assertFalse(self.unit.enabled("com.example.demo.mode"))

    def test_restore_run_twice_is_safe(self):
        self.apply_all()
        self.assertEqual(self.unit.dash("restore").returncode, 0)
        second = self.unit.dash("restore")
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertIn("Nothing to restore", second.stdout)
        self.assertFalse(self.unit.enabled("com.example.demo.mode"))
        for name in SEVEN:
            self.assertTrue(self.unit.enabled(name))

    def test_restore_package_restores_one(self):
        self.apply_all()
        result = self.unit.dash("restore", "--package", "com.example.weather")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.unit.enabled("com.example.weather"))
        self.assertEqual(self.enables(), ["com.example.weather"])
        self.assertNotIn("com.example.weather", [e["package"] for e in load_record(self.unit)["applied"]])

    def test_restore_package_not_in_the_record_is_a_usage_error(self):
        self.apply_all()
        self.assertEqual(self.unit.dash("restore", "--package", "com.example.radio").returncode, 64)
        self.assertEqual(self.enables(), [])

    def test_restore_last_batch_restores_only_the_most_recent_batch(self):
        self.apply_all()
        result = self.unit.dash("restore", "--last-batch")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(sorted(self.enables()), sorted(SEVEN[5:]))
        for name in SEVEN[:5]:
            self.assertFalse(self.unit.enabled(name), name)
        for name in SEVEN[5:]:
            self.assertTrue(self.unit.enabled(name), name)

    def test_restore_reports_anything_that_stayed_disabled(self):
        self.apply_all()
        # A package that will not come back: removed from the unit, so `pm enable` fails.
        self.unit.update(lambda s: s.update(packages=[p for p in s["packages"] if p["name"] != "com.example.weather"]))
        result = self.unit.dash("restore")
        self.assertEqual(result.returncode, 3)
        self.assertIn("com.example.weather", result.stdout + result.stderr)
        self.assertIn("com.example.weather", [e["package"] for e in load_record(self.unit)["applied"]])

    def test_restore_with_no_record_says_so(self):
        result = self.unit.dash("restore")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("No record", result.stdout)

    def test_restore_with_an_explicit_record(self):
        self.apply_all()
        moved = os.path.join(self.unit.dir, "saved-record.json")
        os.replace(record_path(self.unit), moved)
        result = self.unit.dash("restore", "--record", moved)
        self.assertEqual(result.returncode, 0, result.stderr)
        for name in SEVEN:
            self.assertTrue(self.unit.enabled(name))

    def test_restore_needs_no_parked_flag_and_fails_cleanly_offline(self):
        self.apply_all()
        self.unit.update(lambda s: s["faults"].update(offline=True))
        result = self.unit.dash("restore")
        self.assertEqual(result.returncode, 2)
        self.assertIn("offline", result.stderr)


class RestoreScriptTest(unittest.TestCase):
    def setUp(self):
        self.unit = FakeUnit()
        self.unit.dash("apply", write_list(self.unit.dir, SEVEN), "--parked")

    def tearDown(self):
        self.unit.cleanup()

    def test_one_enable_line_per_applied_package_and_nothing_else(self):
        result = self.unit.dash("restore-script")
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = [line for line in result.stdout.splitlines() if line.strip()]
        self.assertEqual(lines, ["adb shell pm enable --user 0 %s" % name for name in SEVEN[:5]])

    def test_out_writes_the_script_to_a_file(self):
        out = os.path.join(self.unit.dir, "restore.txt")
        result = self.unit.dash("restore-script", "--out", out)
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = [line for line in read_text(out).splitlines() if line.strip()]
        self.assertEqual(len(lines), 5)
        self.assertTrue(all(line.startswith("adb shell pm enable --user 0 ") for line in lines))

    def test_works_without_a_connected_unit(self):
        self.unit.update(lambda s: s["faults"].update(drop_after=0))
        result = self.unit.dash("restore-script")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(result.stdout.splitlines()), 5)

    def test_never_names_a_package_that_was_disabled_beforehand(self):
        self.assertNotIn("com.example.demo.mode", self.unit.dash("restore-script").stdout)


if __name__ == "__main__":
    unittest.main()

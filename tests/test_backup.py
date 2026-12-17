"""M2: backup."""
import hashlib
import json
import os
import unittest

from support import FakeUnit, read_text

READ_ONLY = (
    ["pm", "list", "packages"], ["getprop"], ["settings", "list"], ["cmd", "package", "resolve-activity"],
    ["cmd", "package", "query-activities"], ["wm", "size"], ["cat", "/proc/meminfo"], ["dumpsys", "package"],
)
EXPECTED = [
    "disabled.txt", "enabled.txt", "getprop.txt", "home-claimants.txt", "home.txt", "manifest.json", "packages.txt",
    "probe.json", "settings-global.txt", "settings-secure.txt", "settings-system.txt",
]


def is_read_only(words):
    return any(words[: len(prefix)] == prefix for prefix in READ_ONLY)


class BackupTest(unittest.TestCase):
    def setUp(self):
        self.unit = FakeUnit()
        self.out = os.path.join(self.unit.dir, "backup")

    def tearDown(self):
        self.unit.cleanup()

    def test_writes_every_expected_file_and_a_matching_manifest(self):
        result = self.unit.dash("backup", "--out", self.out)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(sorted(os.listdir(self.out)), EXPECTED)
        with open(os.path.join(self.out, "manifest.json"), encoding="utf-8") as handle:
            manifest = json.load(handle)
        self.assertEqual(sorted(manifest["files"]), [f for f in EXPECTED if f != "manifest.json"])
        for name, digest in manifest["files"].items():
            with open(os.path.join(self.out, name), "rb") as handle:
                self.assertEqual(hashlib.sha256(handle.read()).hexdigest(), digest, name)

    def test_files_hold_what_the_unit_reported(self):
        self.unit.dash("backup", "--out", self.out)
        read = lambda name: read_text(self.out, name)
        self.assertIn("package:/system/app/AppStore/AppStore.apk=com.example.appstore", read("packages.txt"))
        self.assertIn("package:com.example.demo.mode", read("disabled.txt"))
        self.assertNotIn("com.example.demo.mode", read("enabled.txt"))
        self.assertIn("[ro.build.id]: [UP1A.231005.007]", read("getprop.txt"))
        self.assertIn("default_input_method=", read("settings-secure.txt"))
        self.assertIn("com.example.launcher/.Main", read("home.txt"))

    def test_default_location_is_under_dash_home_by_unit_id(self):
        result = self.unit.dash("backup")
        self.assertEqual(result.returncode, 0, result.stderr)
        units = os.listdir(self.unit.home)
        self.assertEqual(len(units), 1)
        self.assertRegex(units[0], r"^[0-9a-f]{12}$")
        backups = os.listdir(os.path.join(self.unit.home, units[0], "backups"))
        self.assertEqual(len(backups), 1)

    def test_backup_changes_nothing_on_the_unit(self):
        before = self.unit.state()["packages"]
        self.unit.dash("backup", "--out", self.out)
        self.assertEqual(self.unit.state()["packages"], before)
        for words in self.unit.shell_log():
            self.assertTrue(is_read_only(words), words)

    def test_refuses_to_overwrite_an_existing_backup(self):
        self.unit.dash("backup", "--out", self.out)
        result = self.unit.dash("backup", "--out", self.out)
        self.assertEqual(result.returncode, 64)


if __name__ == "__main__":
    unittest.main()

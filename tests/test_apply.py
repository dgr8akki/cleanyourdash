"""M4: plan and apply."""
import unittest

from support import SEVEN, FakeUnit, changes, record_path, write_list


class UnitCase(unittest.TestCase):
    def setUp(self):
        self.unit = FakeUnit()

    def tearDown(self):
        self.unit.cleanup()

    def listfile(self, packages, keep=()):
        return write_list(self.unit.dir, packages, keep)


class PlanTest(UnitCase):
    def test_plan_changes_nothing(self):
        before = self.unit.state()["packages"]
        result = self.unit.dash("plan", self.listfile(SEVEN + ["com.example.radio"]))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.unit.state()["packages"], before)
        self.assertEqual(changes(self.unit), [])
        self.assertIsNone(record_path(self.unit))
        self.assertIn("com.example.appstore", result.stdout)
        self.assertIn("com.example.radio", result.stdout)
        self.assertIn("keyword", result.stdout)

    def test_plan_shows_refusals_and_exits_1_for_a_core_package(self):
        result = self.unit.dash("plan", self.listfile(["com.example.weather", "com.android.systemui"]))
        self.assertEqual(result.returncode, 1)
        self.assertIn("com.android.systemui", result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()

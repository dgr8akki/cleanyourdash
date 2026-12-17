"""M4: plan and apply."""
import os
import unittest

from support import SEVEN, FakeUnit, changes, load_record, record_path, write_list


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


class ApplyTest(UnitCase):
    # the guard -----------------------------------------------------------------

    def test_apply_without_parked_exits_1_and_changes_nothing(self):
        result = self.unit.dash("apply", self.listfile(SEVEN))
        self.assertEqual(result.returncode, 1)
        self.assertIn("--parked", result.stderr)
        self.assertIn("park", result.stderr.lower())
        self.assertEqual(self.unit.log(), [])
        self.assertIsNone(record_path(self.unit))

    def test_a_list_with_a_core_package_exits_1_before_any_change(self):
        result = self.unit.dash("apply", self.listfile(["com.example.weather", "com.android.settings"]), "--parked")
        self.assertEqual(result.returncode, 1)
        self.assertIn("com.android.settings", result.stderr)
        self.assertEqual(changes(self.unit), [])
        self.assertTrue(self.unit.enabled("com.example.weather"))

    def test_core_cannot_be_allowed(self):
        result = self.unit.dash("apply", self.listfile(["com.android.settings"]), "--parked",
                                "--allow", "com.android.settings")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(changes(self.unit), [])

    def test_a_list_with_the_home_owner_exits_1_before_any_change(self):
        result = self.unit.dash("apply", self.listfile(["com.example.weather", "com.example.launcher"]), "--parked",
                                "--allow", "com.example.launcher")
        self.assertEqual(result.returncode, 1)
        self.assertIn("com.example.launcher", result.stderr)
        self.assertEqual(changes(self.unit), [])

    def test_vehicle_keyword_and_link_packages_are_skipped_without_allow(self):
        protected = ["com.syu.example.canbus", "com.example.radio", "com.example.carbitlink"]
        result = self.unit.dash("apply", self.listfile(protected + ["com.example.weather"]), "--parked")
        self.assertEqual(result.returncode, 0, result.stderr)
        for name in protected:
            self.assertTrue(self.unit.enabled(name), name)
            self.assertIn(name, result.stdout)
        self.assertFalse(self.unit.enabled("com.example.weather"))

    def test_allow_permits_exactly_the_named_package(self):
        listed = ["com.syu.example.canbus", "com.example.radio", "com.example.carbitlink"]
        result = self.unit.dash("apply", self.listfile(listed), "--parked", "--allow", "com.example.carbitlink")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.unit.enabled("com.example.carbitlink"))
        self.assertTrue(self.unit.enabled("com.syu.example.canbus"))
        self.assertTrue(self.unit.enabled("com.example.radio"))
        self.assertTrue(load_record(self.unit)["applied"][0]["allowed"])

    def test_allow_takes_no_wildcard_and_must_name_a_listed_package(self):
        path = self.listfile(["com.syu.example.canbus"])
        for value in ("com.syu.*", "*", "all", "com.example.radio"):
            result = self.unit.dash("apply", path, "--parked", "--allow", value)
            self.assertEqual(result.returncode, 64, value)
        self.assertEqual(changes(self.unit), [])

    def test_no_projection_lets_a_listed_bridge_through(self):
        result = self.unit.dash("apply", self.listfile(["com.example.carbitlink"]), "--parked", "--no-projection")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.unit.enabled("com.example.carbitlink"))

    def test_keep_lines_are_never_disabled(self):
        result = self.unit.dash("apply", self.listfile(["com.example.weather"], keep=["com.example.weather"]), "--parked")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.unit.enabled("com.example.weather"))

    # the record ----------------------------------------------------------------

    def test_the_record_is_written_before_the_first_change(self):
        result = self.unit.dash("apply", self.listfile(SEVEN), "--parked")
        self.assertEqual(result.returncode, 0, result.stderr)
        record = load_record(self.unit)
        self.assertEqual(record["schema"], 1)
        self.assertEqual(record["home_before"], "com.example.launcher/.Main")
        self.assertEqual(record["disabled_before"], ["com.example.demo.mode"])
        self.assertEqual(record["unit"]["family"], "fyt")
        self.assertEqual(record["unit"]["android"], "14")
        self.assertEqual([e["package"] for e in record["applied"]], SEVEN[:5])
        for entry in record["applied"]:
            self.assertEqual(entry["batch"], 1)
            self.assertTrue(entry["verified"])
            self.assertTrue(entry["list"].endswith("debloat.txt"))
            self.assertRegex(entry["at"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")

    def test_record_lives_under_the_unit_id_never_the_serial(self):
        self.unit.dash("apply", self.listfile(SEVEN), "--parked")
        unit_id = os.path.basename(os.path.dirname(record_path(self.unit)))
        self.assertRegex(unit_id, r"^[0-9a-f]{12}$")
        with open(record_path(self.unit), encoding="utf-8") as handle:
            text = handle.read()
        self.assertNotIn("FAKESERIAL", text)
        self.assertNotIn("192.0.2.10", text)

    def test_when_the_record_cannot_be_written_nothing_is_changed(self):
        blocker = os.path.join(self.unit.dir, "not-a-folder")
        with open(blocker, "w") as handle:
            handle.write("x")
        result = self.unit.dash("apply", self.listfile(SEVEN), "--parked", DASH_HOME=blocker)
        self.assertEqual(result.returncode, 1)
        self.assertIn("record", result.stderr.lower())
        self.assertEqual(changes(self.unit), [])

    # batches -------------------------------------------------------------------

    def test_a_batch_stops_at_n_and_a_second_run_continues(self):
        path = self.listfile(SEVEN)
        first = self.unit.dash("apply", path, "--parked", "--batch", "3")
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(self.unit.disabled_set() - {"com.example.demo.mode"}, set(SEVEN[:3]))
        second = self.unit.dash("apply", path, "--parked", "--batch", "3")
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(self.unit.disabled_set() - {"com.example.demo.mode"}, set(SEVEN[:6]))
        third = self.unit.dash("apply", path, "--parked")
        self.assertEqual(self.unit.disabled_set() - {"com.example.demo.mode"}, set(SEVEN))
        batches = [e["batch"] for e in load_record(self.unit)["applied"]]
        self.assertEqual(batches, [1, 1, 1, 2, 2, 2, 3])
        fourth = self.unit.dash("apply", path, "--parked")
        self.assertEqual(fourth.returncode, 0)
        self.assertIn("Nothing left", fourth.stdout)
        self.assertEqual(len(load_record(self.unit)["applied"]), 7)
        self.assertEqual(load_record(self.unit)["disabled_before"], ["com.example.demo.mode"])

    def test_default_batch_is_five_and_larger_batches_are_refused(self):
        path = self.listfile(SEVEN)
        self.assertEqual(self.unit.dash("apply", path, "--parked", "--batch", "6").returncode, 64)
        self.assertEqual(self.unit.dash("apply", path, "--parked", "--batch", "0").returncode, 64)
        self.assertEqual(changes(self.unit), [])
        self.unit.dash("apply", path, "--parked")
        self.assertEqual(len(load_record(self.unit)["applied"]), 5)

    def test_one_pm_command_per_adb_call(self):
        self.unit.dash("apply", self.listfile(SEVEN), "--parked")
        for words in changes(self.unit):
            self.assertEqual(words[:4], ["pm", "disable-user", "--user", "0"])
            self.assertEqual(len(words), 5)
        self.assertEqual(len(changes(self.unit)), 5)

    def test_already_disabled_packages_are_skipped(self):
        result = self.unit.dash("apply", self.listfile(["com.example.demo.mode", "com.example.weather"]), "--parked")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([w[4] for w in changes(self.unit)], ["com.example.weather"])
        self.assertEqual([e["package"] for e in load_record(self.unit)["applied"]], ["com.example.weather"])

    def test_prints_the_car_checklist_after_a_batch(self):
        result = self.unit.dash("apply", self.listfile(SEVEN), "--parked")
        self.assertIn("reverse", result.stdout.lower())
        self.assertIn("steering wheel", result.stdout.lower())
        self.assertIn("not proof", result.stdout)
        self.assertIn("restore --last-batch", result.stdout)

    # faults --------------------------------------------------------------------

    def test_each_disable_is_verified_and_a_silent_noop_exits_3(self):
        self.unit.update(lambda s: s["faults"].update(silent_noop=["com.example.weather"]))
        result = self.unit.dash("apply", self.listfile(SEVEN[:3]), "--parked")
        self.assertEqual(result.returncode, 3)
        self.assertIn("com.example.weather", result.stdout + result.stderr)
        verify_calls = [w for w in self.unit.shell_log() if w == ["pm", "list", "packages", "-d"]]
        self.assertGreaterEqual(len(verify_calls), 3)
        entries = {e["package"]: e for e in load_record(self.unit)["applied"]}
        self.assertFalse(entries["com.example.weather"]["verified"])
        self.assertTrue(entries["com.example.appstore"]["verified"])
        self.assertFalse(self.unit.enabled("com.example.adservice"))

    def test_a_refused_disable_is_reported_and_the_run_continues(self):
        self.unit.update(lambda s: s["faults"].update(refuse_disable=["com.example.appstore"]))
        result = self.unit.dash("apply", self.listfile(SEVEN[:3]), "--parked")
        self.assertEqual(result.returncode, 3)
        self.assertIn("com.example.appstore", result.stdout + result.stderr)
        self.assertTrue(self.unit.enabled("com.example.appstore"))
        self.assertFalse(self.unit.enabled("com.example.weather"))
        self.assertFalse(self.unit.enabled("com.example.adservice"))
        entries = {e["package"]: e for e in load_record(self.unit)["applied"]}
        self.assertEqual(entries["com.example.appstore"]["result"], "refused")

    def test_a_package_refused_earlier_is_not_retried(self):
        self.unit.update(lambda s: s["faults"].update(refuse_disable=["com.example.appstore"]))
        path = self.listfile(SEVEN[:2])
        self.unit.dash("apply", path, "--parked")
        second = self.unit.dash("apply", path, "--parked")
        self.assertEqual(second.returncode, 0, second.stderr)
        attempts = [w for w in changes(self.unit) if w[-1] == "com.example.appstore"]
        self.assertEqual(len(attempts), 1)

    def test_a_dropped_connection_mid_batch_leaves_a_record_that_matches_the_unit(self):
        calls_before_changes = None
        # Find how many adb calls apply makes before its first change, then drop two packages in.
        probe = FakeUnit()
        try:
            probe.dash("apply", write_list(probe.dir, SEVEN), "--parked")
            for index, argv in enumerate(probe.log()):
                if "disable-user" in argv:
                    calls_before_changes = index
                    break
        finally:
            probe.cleanup()
        self.unit.update(lambda s: s["faults"].update(drop_after=calls_before_changes + 3))
        result = self.unit.dash("apply", self.listfile(SEVEN), "--parked")
        self.assertEqual(result.returncode, 2)
        self.assertIn("lost", result.stderr)
        record = load_record(self.unit)
        changed = self.unit.disabled_set() - set(record["disabled_before"])
        self.assertTrue(changed)
        recorded = {e["package"] for e in record["applied"]}
        self.assertTrue(changed <= recorded, (changed, recorded))
        for entry in record["applied"]:
            if entry["verified"]:
                self.assertFalse(self.unit.enabled(entry["package"]))
        # Reconnect: the next run reconciles the record with the unit and carries on.
        self.unit.update(lambda s: s["faults"].pop("drop_after"))
        again = self.unit.dash("apply", self.listfile(SEVEN), "--parked")
        self.assertEqual(again.returncode, 0, again.stderr)
        record = load_record(self.unit)
        packages = [e["package"] for e in record["applied"]]
        self.assertEqual(sorted(packages), sorted(set(packages)))
        for entry in record["applied"]:
            self.assertTrue(entry["verified"], entry)
            self.assertFalse(self.unit.enabled(entry["package"]))


if __name__ == "__main__":
    unittest.main()

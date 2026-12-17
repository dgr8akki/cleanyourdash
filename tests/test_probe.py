"""M2: probe."""
import json
import unittest

from support import FakeUnit

from dashlib import adb, probe


def run_probe(unit):
    return probe.probe(adb.Adb(env=unit.env()))


class ProbeTest(unittest.TestCase):
    def setUp(self):
        self.units = []

    def tearDown(self):
        for unit in self.units:
            unit.cleanup()

    def unit(self, fixture="fyt-android14-1280x720"):
        unit = FakeUnit(fixture)
        self.units.append(unit)
        return unit

    def test_reports_release_sdk_build_model_and_screen(self):
        info = run_probe(self.unit())
        self.assertEqual(info["android"], "14")
        self.assertEqual(info["sdk"], 34)
        self.assertEqual(info["build"], "UP1A.231005.007")
        self.assertEqual(info["model"], "example7865")
        self.assertEqual(info["screen"], "1280x720")
        self.assertEqual(info["platform"], "ums9620")
        self.assertEqual(info["memory_mb"], 7629)

    def test_reports_the_true_android_version_when_settings_claims_newer(self):
        info = run_probe(self.unit("fyt-android8-claims13"))
        self.assertEqual(info["android"], "8.1")
        self.assertEqual(info["sdk"], 27)
        self.assertEqual(info["android_claimed"], "13")

    def test_recognises_each_family(self):
        self.assertEqual(run_probe(self.unit())["family"], "fyt")
        self.assertEqual(run_probe(self.unit("mtc-px6-android8"))["family"], "mtc")
        self.assertEqual(run_probe(self.unit("generic-android10"))["family"], "generic")
        self.assertEqual(probe.detect_family(["com.tw.core", "android"]), "tw")
        self.assertEqual(probe.detect_family(["com.example.microntek.x"]), "mtc")
        self.assertEqual(probe.detect_family(["com.syu.msx"]), "generic")

    def test_family_is_never_taken_from_the_brand(self):
        unit = self.unit("generic-android10")
        unit.update(lambda s: s["props"].update({"ro.product.brand": "fyt", "ro.product.manufacturer": "FYT"}))
        self.assertEqual(run_probe(unit)["family"], "generic")

    def test_reports_the_home_owner_and_every_app_that_answers_home(self):
        info = run_probe(self.unit())
        self.assertEqual(info["home"], "com.example.launcher/.Main")
        self.assertEqual(info["home_owner"], "com.example.launcher")
        self.assertEqual(info["home_claimants"], ["com.android.settings", "com.example.launcher"])

    def test_detects_a_phone_projection_bridge(self):
        self.assertEqual(run_probe(self.unit())["projection"], ["com.example.carbitlink", "com.example.carlink"])
        self.assertEqual(run_probe(self.unit("mtc-px6-android8"))["projection"], ["com.example.easyconn"])
        self.assertEqual(run_probe(self.unit("generic-android10"))["projection"], [])

    def test_reports_the_active_keyboard(self):
        self.assertEqual(run_probe(self.unit())["keyboard"], "com.android.inputmethod.latin")

    def test_unit_id_is_a_hash_of_the_fingerprint_not_the_serial(self):
        info = run_probe(self.unit())
        self.assertRegex(info["unit_id"], r"^[0-9a-f]{12}$")
        self.assertNotIn("FAKESERIAL", json.dumps(info))
        self.assertNotIn("192.0.2.10", json.dumps(info))

    def test_json_output_is_valid_and_stable(self):
        unit = self.unit()
        first = unit.dash("probe", "--json")
        second = unit.dash("probe", "--json")
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stdout, second.stdout)
        data = json.loads(first.stdout)
        self.assertEqual(data["family"], "fyt")
        self.assertEqual(list(data), sorted(data))

    def test_text_output_names_the_true_version(self):
        result = self.unit("fyt-android8-claims13").dash("probe")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Android 8.1", result.stdout)
        self.assertIn("claims Android 13", result.stdout)

    def test_probe_fails_with_exit_2_when_unauthorized(self):
        unit = self.unit()
        unit.update(lambda s: s["faults"].update(unauthorized=True))
        result = unit.dash("probe")
        self.assertEqual(result.returncode, 2)
        self.assertIn("Allow", result.stderr)


if __name__ == "__main__":
    unittest.main()

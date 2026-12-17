"""M1: the adb wrapper."""
import os
import unittest

from support import FakeUnit

from dashlib import adb
from dashlib.errors import DashError


class AdbTest(unittest.TestCase):
    def setUp(self):
        self.unit = FakeUnit()

    def tearDown(self):
        self.unit.cleanup()

    def make(self, **env):
        return adb.Adb(env=self.unit.env(**env))

    def assertConnectionError(self, call, *words):
        with self.assertRaises(DashError) as caught:
            call()
        self.assertEqual(caught.exception.code, 2)
        for word in words:
            self.assertIn(word, caught.exception.message)
        return caught.exception

    def test_runs_a_shell_command_and_returns_its_output(self):
        self.assertEqual(self.make().shell("getprop", "ro.build.version.sdk").strip(), "34")

    def test_passes_serial_when_dash_serial_is_set(self):
        self.make(DASH_SERIAL="192.0.2.10:5555").shell("wm", "size")
        self.assertEqual(self.unit.log()[-1][:3], ["-s", "192.0.2.10:5555", "shell"])

    def test_no_serial_flag_without_dash_serial(self):
        self.make().shell("wm", "size")
        self.assertEqual(self.unit.log()[-1][:1], ["shell"])

    def test_unauthorized_is_exit_2_with_a_plain_message(self):
        self.unit.update(lambda s: s["faults"].update(unauthorized=True))
        self.assertConnectionError(lambda: self.make().shell("wm", "size"), "Allow")

    def test_offline_is_exit_2_with_a_plain_message(self):
        self.unit.update(lambda s: s["faults"].update(offline=True))
        self.assertConnectionError(lambda: self.make().shell("wm", "size"), "offline")

    def test_no_device_is_exit_2_with_a_plain_message(self):
        self.unit.update(lambda s: s["faults"].update(drop_after=0))
        self.assertConnectionError(lambda: self.make().shell("wm", "size"), "No head unit")

    def test_unknown_serial_is_exit_2(self):
        self.assertConnectionError(
            lambda: self.make(DASH_SERIAL="192.0.2.99:5555").shell("wm", "size"), "No head unit"
        )

    def test_ensure_device_reports_unauthorized(self):
        self.unit.update(lambda s: s["faults"].update(unauthorized=True))
        self.assertConnectionError(lambda: self.make().ensure_device(), "Allow")

    def test_ensure_device_reports_no_device(self):
        self.unit.update(lambda s: s["faults"].update(drop_after=0))
        self.assertConnectionError(lambda: self.make().ensure_device(), "No head unit")

    def test_ensure_device_accepts_a_ready_unit(self):
        self.make().ensure_device()

    def test_never_joins_two_commands_into_one_shell_call(self):
        before = len(self.unit.log())
        for bad in ("pm list packages; reboot", "a && b", "a | b", "$(reboot)", "a\nb"):
            with self.assertRaises(DashError) as caught:
                self.make().shell(*bad.split(" "))
            self.assertEqual(caught.exception.code, 64)
        self.assertEqual(len(self.unit.log()), before)

    def test_each_word_is_sent_as_its_own_argument(self):
        self.make().shell("pm", "list", "packages", "-d")
        self.assertEqual(self.unit.shell_log()[-1], ["pm", "list", "packages", "-d"])

    def test_dropped_connection_is_exit_2(self):
        self.unit.update(lambda s: s["faults"].update(drop_after=2))
        device = self.make()
        device.shell("wm", "size")
        device.shell("wm", "size")
        self.assertConnectionError(lambda: device.shell("wm", "size"), "lost")

    def test_missing_adb_binary_is_exit_2(self):
        missing = os.path.join(self.unit.dir, "no-such-adb")
        self.assertConnectionError(lambda: self.make(DASH_ADB=missing).shell("wm", "size"), "adb")

    def test_command_failure_is_returned_not_raised(self):
        self.unit.update(lambda s: s["faults"].update(refuse_disable=["com.example.store"]))
        result = self.make().run_shell("pm", "list", "packages", "-z")
        self.assertEqual(result.code, 0)
        result = self.make().run_shell("dumpsys", "nothing", "here")
        self.assertNotEqual(result.code, 0)


if __name__ == "__main__":
    unittest.main()

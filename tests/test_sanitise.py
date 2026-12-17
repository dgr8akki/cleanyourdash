"""M6: finding and removing identifiers."""
import unittest

import support  # noqa: F401  (puts tools/ on the path)

from dashlib import sanitise


class SanitiseTest(unittest.TestCase):
    def test_finds_each_kind_of_identifier(self):
        found = sanitise.find("ip 10.1.2.3 mac 02:00:5e:10:00:01 mail owner@example.com")
        kinds = {kind for kind, _ in found}
        self.assertEqual(kinds, {"IP address", "MAC address", "account"})

    def test_documentation_addresses_are_allowed(self):
        self.assertEqual(sanitise.find("adb connect 192.0.2.10:5555"), [])

    def test_versions_are_not_addresses(self):
        self.assertEqual(sanitise.find("V:1.0 UP1A.231005.007 Android 14.0.1"), [])

    def test_clean_removes_known_secrets_and_patterns(self):
        text = sanitise.clean("serial FAKESERIAL0001 at 10.0.0.5", secrets=["FAKESERIAL0001"])
        self.assertNotIn("FAKESERIAL0001", text)
        self.assertNotIn("10.0.0.5", text)


if __name__ == "__main__":
    unittest.main()

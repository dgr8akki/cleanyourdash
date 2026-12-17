"""M3: the rules files themselves."""
import re
import unittest

import support  # noqa: F401  (puts tools/ on the path)

from dashlib import data


class RulesFileTest(unittest.TestCase):
    def setUp(self):
        self.rules = data.protected()

    def each_rule(self):
        for section in ("core", "vehicle", "link"):
            for rule in self.rules[section]:
                yield section, rule

    def test_every_rule_has_a_reason_and_a_source(self):
        for section, rule in self.each_rule():
            self.assertTrue(rule.get("reason", "").strip(), rule)
            self.assertTrue(rule.get("source", "").strip(), rule)
        self.assertTrue(self.rules["keyword"]["reason"].strip())
        self.assertTrue(self.rules["keyword"]["source"].strip())

    def test_every_pattern_compiles(self):
        for section, rule in self.each_rule():
            re.compile(rule["pattern"])

    def test_core_and_vehicle_patterns_are_anchored(self):
        for section, rule in self.each_rule():
            if section != "link":
                self.assertTrue(rule["pattern"].startswith("^") and rule["pattern"].endswith("$"), rule)

    def test_keyword_words_match_the_design(self):
        words = set(self.rules["keyword"]["words"])
        for word in ("mcu", "canbus", "can", "car", "radio", "camera", "reverse", "steering", "swc",
                     "amp", "dsp", "tpms", "obd", "gps", "ota", "launcher", "keyboard", "ime"):
            self.assertIn(word, words)

    def test_vehicle_rules_name_known_families(self):
        families = {f["id"] for f in data.families()["families"]}
        for rule in self.rules["vehicle"]:
            self.assertIn(rule["family"], families)


if __name__ == "__main__":
    unittest.main()

"""M3: the classifier and the rules file."""
import json
import os
import unittest

from support import TESTS

from dashlib import classify

VECTORS = os.path.join(TESTS, "vectors", "classify.json")


def load_vectors():
    with open(VECTORS, encoding="utf-8") as handle:
        return json.load(handle)


def run(package, **context):
    ctx = dict(load_vectors()["context"])
    ctx.update(context)
    result = classify.classify(
        [package], family=ctx["family"], home_owner=ctx["home_owner"],
        home_claimants=ctx["home_claimants"], keyboard=ctx["keyboard"],
        listed=ctx["listed"], projection=ctx["projection"],
    )
    return result[package]


class VectorTest(unittest.TestCase):
    def test_every_vector_maps_to_its_expected_class(self):
        vectors = load_vectors()["vectors"]
        self.assertGreater(len(vectors), 50)
        for vector in vectors:
            with self.subTest(package=vector["package"], context=vector.get("context")):
                got = run(vector["package"], **vector.get("context", {}))
                self.assertEqual(got.cls, vector["expected"], got.reason)


class RuleOrderTest(unittest.TestCase):
    def test_core_wins_over_every_later_rule(self):
        # com.android.settings answers Home, is listed and would be a keyword on another name
        got = run("com.android.settings", home_owner="com.android.settings",
                  listed=["com.android.settings"])
        self.assertEqual(got.cls, "core")
        got = run("com.example.keyboard", home_owner="com.example.keyboard",
                  listed=["com.example.keyboard"])
        self.assertEqual(got.cls, "core")

    def test_home_owner_and_claimants_are_home(self):
        self.assertEqual(run("com.example.launcher3", home_owner="com.example.launcher3").cls, "home")
        self.assertEqual(run("com.example.otherhome", home_claimants=["com.example.otherhome"]).cls, "home")
        self.assertEqual(run("com.syu.example.home", home_claimants=["com.syu.example.home"]).cls, "home")

    def test_family_namespaces_are_vehicle_only_for_their_family(self):
        self.assertEqual(run("com.syu.example.x", family="fyt").cls, "vehicle")
        self.assertEqual(run("com.syu.example.x", family="mtc").cls, "unknown")
        self.assertEqual(run("com.microntek.example.x", family="mtc").cls, "vehicle")
        self.assertEqual(run("com.microntek.example.x", family="generic").cls, "unknown")
        self.assertEqual(run("com.tw.example.x", family="tw").cls, "vehicle")

    def test_keyword_matches_whole_segments_only(self):
        self.assertEqual(run("com.example.car.finder").cls, "keyword")
        self.assertEqual(run("com.example.carfinder").cls, "unknown")
        self.assertEqual(run("com.example.ampere").cls, "unknown")
        self.assertEqual(run("com.example.amp").cls, "keyword")
        self.assertEqual(run("com.example.tpms_monitor").cls, "keyword")

    def test_keyword_never_applies_inside_the_android_namespaces(self):
        for name in ("com.android.radio", "com.google.android.car.example", "android.example.camera"):
            self.assertEqual(run(name).cls, "unknown", name)

    def test_link_is_protected_with_projection_and_not_without(self):
        self.assertEqual(run("com.example.carlink", projection=True).cls, "link")
        self.assertTrue(classify.needs_allow("link"))
        self.assertEqual(run("com.example.carlink", projection=False).cls, "unknown")
        self.assertEqual(run("com.example.carlink", projection=False, listed=["com.example.carlink"]).cls, "listed")

    def test_every_class_carries_a_reason(self):
        for name in ("android", "com.example.launcher", "com.syu.ms", "com.example.radio",
                     "com.example.carlink", "com.example.store", "com.example.weather"):
            self.assertTrue(run(name).reason, name)

    def test_override_levels(self):
        self.assertFalse(classify.can_disable("core"))
        self.assertFalse(classify.can_disable("home"))
        for cls in ("vehicle", "keyword", "link"):
            self.assertTrue(classify.needs_allow(cls))
        self.assertFalse(classify.needs_allow("listed"))


if __name__ == "__main__":
    unittest.main()

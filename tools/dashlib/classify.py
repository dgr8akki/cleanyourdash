"""The protection model. A pure function: it never talks to the unit.

Rules are checked in this order and the first match wins:
core, home, vehicle, keyword, link, listed, unknown.
"""
import collections
import re

from . import data

Classification = collections.namedtuple("Classification", "cls reason")

CLASSES = ("core", "home", "vehicle", "keyword", "link", "listed", "unknown")
NEVER = ("core", "home")
NEEDS_ALLOW = ("vehicle", "keyword", "link")

DESCRIPTIONS = {
    "core": "Android itself. Never disabled, no override.",
    "home": "Your home screen. Never disabled, no override.",
    "vehicle": "Car functions of this board family. Kept unless the unit list shows evidence and you allow that one package.",
    "keyword": "Names that point to a car function. Kept unless the unit list shows evidence and you allow that one package.",
    "link": "Phone projection bridges. Kept while you use CarPlay or Android Auto.",
    "listed": "Named in the list being applied.",
    "unknown": "Not known yet. Inspect with dumpsys package, explain it, and ask before adding it to a list.",
}

SEGMENT_SPLIT = re.compile(r"[._-]")


def can_disable(cls):
    return cls not in NEVER


def needs_allow(cls):
    return cls in NEEDS_ALLOW


def _first(rules, name):
    for rule in rules:
        if re.search(rule["pattern"], name):
            return rule
    return None


def classify_one(name, family, home_owner=None, home_claimants=(), keyboard=None, listed=(),
                 projection=True, rules=None):
    rules = rules or data.protected()

    rule = _first(rules["core"], name)
    if rule:
        return Classification("core", rule["reason"])
    if keyboard and name == keyboard:
        return Classification("core", "The keyboard the unit uses right now.")

    if name == home_owner:
        return Classification("home", "The app that owns the Home screen. Changing Home is out of scope.")
    if name in home_claimants:
        return Classification("home", "Answers the Home button. Disabling it can leave the unit without a home screen.")

    rule = _first([r for r in rules["vehicle"] if r["family"] == family], name)
    if rule:
        return Classification("vehicle", rule["reason"])

    keyword = rules["keyword"]
    if not any(name.startswith(ns) for ns in keyword["exempt_namespaces"]):
        words = set(keyword["words"])
        hits = [seg for seg in SEGMENT_SPLIT.split(name.lower()) if seg in words]
        if hits:
            return Classification("keyword", 'Name contains "%s". %s' % (hits[0], keyword["reason"]))

    if projection:
        rule = _first(rules["link"], name)
        if rule:
            return Classification("link", rule["reason"])

    if name in listed:
        return Classification("listed", "Named in the list being applied.")
    return Classification("unknown", DESCRIPTIONS["unknown"])


def classify(packages, family, home_owner=None, home_claimants=(), keyboard=None, listed=(),
             projection=True, rules=None):
    rules = rules or data.protected()
    listed = set(listed)
    claimants = set(home_claimants)
    return {
        name: classify_one(name, family, home_owner, claimants, keyboard, listed, projection, rules)
        for name in packages
    }

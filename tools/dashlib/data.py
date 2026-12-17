"""Paths and the data files under data/."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, "data")


def load_json(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as handle:
        return json.load(handle)


def families():
    return load_json("families.json")


def protected():
    return load_json("protected.json")


def dash_home(env):
    return env.get("DASH_HOME") or os.path.join(os.path.expanduser("~"), ".cleanyourdash")


def unit_dir(env, unit_id):
    return os.path.join(dash_home(env), unit_id)

"""The record: what apply changed, written before every change, so restore can undo it."""
import datetime
import json
import os

from . import data
from .errors import REFUSED, DashError


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def path(env, unit_id):
    return os.path.join(data.unit_dir(env, unit_id), "record.json")


def read(file_path):
    with open(file_path, encoding="utf-8") as handle:
        record = json.load(handle)
    if record.get("schema") != 1:
        raise DashError(REFUSED, "%s is not a record this version understands." % file_path)
    return record


def load(env, unit_id):
    file_path = path(env, unit_id)
    return read(file_path) if os.path.isfile(file_path) else None

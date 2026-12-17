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


def new(identity, snap):
    return {
        "schema": 1,
        "created": now(),
        "unit": {
            "family": snap["family"],
            "model": identity["model"],
            "android": identity["android"],
            "sdk": identity["sdk"],
            "build": identity["build"],
        },
        "home_before": snap["home"],
        "disabled_before": sorted(snap["disabled"]),
        "applied": [],
    }


def save(env, unit_id, record):
    """Write atomically. A record that cannot be written stops the run."""
    return save_to(path(env, unit_id), record)


def save_to(file_path, record):
    try:
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        tmp = file_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump(record, handle, indent=2)
            handle.write("\n")
        os.replace(tmp, file_path)
    except OSError as problem:
        raise DashError(
            REFUSED,
            "Could not write the record to %s (%s). Stopped before changing anything else; "
            "set DASH_HOME to a folder you can write to." % (file_path, problem.strerror or problem),
        )
    return file_path


def next_batch(record):
    return max([e["batch"] for e in record["applied"]] or [0]) + 1


def reconcile(record, disabled):
    """After a lost connection: settle entries whose result was never confirmed."""
    kept = []
    for entry in record["applied"]:
        if entry.get("result") == "pending":
            if entry["package"] in disabled:
                entry["result"], entry["verified"] = "disabled", True
            else:
                continue  # the disable never reached the unit
        kept.append(entry)
    changed = len(kept) != len(record["applied"]) or any(e.get("result") == "pending" for e in record["applied"])
    record["applied"] = kept
    return changed


def all_paths(env):
    """Every record under DASH_HOME."""
    home = data.dash_home(env)
    if not os.path.isdir(home):
        return []
    found = []
    for name in sorted(os.listdir(home)):
        candidate = os.path.join(home, name, "record.json")
        if os.path.isfile(candidate):
            found.append(candidate)
    return found


def undoable(record):
    """Entries restore can act on: never a refused change, never a package that was off before."""
    before = set(record["disabled_before"])
    return [e for e in record["applied"] if e.get("result") != "refused" and e["package"] not in before]

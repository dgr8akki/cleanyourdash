"""restore and restore-script: undo what apply did, from the record."""
import os

from . import probe, record
from .errors import REFUSED, UNEXPECTED_STATE, USAGE, DashError


def find(device, env, explicit=None):
    """The record to use: the one named, else the connected unit's."""
    if explicit:
        if not os.path.isfile(explicit):
            raise DashError(USAGE, "No record at %s." % explicit)
        return explicit
    device.ensure_device()
    candidate = record.path(env, probe.identity(device)["unit_id"])
    return candidate if os.path.isfile(candidate) else None


def restore(device, env, record_file=None, package=None, last_batch=False, out=print):
    device.ensure_device()
    path = find(device, env, record_file)
    if path is None:
        out("No record of changes for this unit, so there is nothing to restore.")
        return 0
    rec = record.read(path)
    targets = record.undoable(rec)
    if package:
        if package in rec["disabled_before"]:
            raise DashError(
                REFUSED,
                "%s was already disabled before the first apply, so restore leaves it as it was. "
                "Turn it on from the unit's Settings, Apps page if you want it." % package,
            )
        targets = [e for e in targets if e["package"] == package]
        if not targets:
            raise DashError(USAGE, "%s is not in the record, so restore did not change it." % package)
    elif last_batch and targets:
        newest = max(e["batch"] for e in targets)
        targets = [e for e in targets if e["batch"] == newest]
    if not targets:
        out("Nothing to restore: everything in the record is already back on.")
        return 0

    for entry in targets:
        device.run_shell("pm", "enable", "--user", "0", entry["package"])
    enabled = set(probe.parse_packages(device.shell("pm", "list", "packages", "-e")))

    stuck = []
    rec.setdefault("restored", [])
    for entry in targets:
        if entry["package"] in enabled:
            rec["applied"].remove(entry)
            done = dict(entry)
            done["restored_at"] = record.now()
            rec["restored"].append(done)
            out("  enabled  %s" % entry["package"])
        else:
            stuck.append(entry["package"])
    record.save_to(path, rec)
    if stuck:
        raise DashError(
            UNEXPECTED_STATE,
            "These are still not enabled: %s. Try again, or turn them on from the unit's "
            "Settings, Apps page (docs/restore.md)." % ", ".join(stuck),
        )
    out("Restored %d package%s." % (len(targets), "" if len(targets) == 1 else "s"))
    return 0

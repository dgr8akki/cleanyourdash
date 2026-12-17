"""plan and apply: guard, then record, then disable one package per adb call and verify each."""
import collections
import os

from . import classify, data, lists, probe, record
from .errors import REFUSED, UNEXPECTED_STATE, USAGE, DashError

MAX_BATCH = 5
Step = collections.namedtuple("Step", "package action cls reason allowed")

PARKED = (
    "apply changes the head unit, so it only runs in a parked car. Park, keep the car "
    "parked for the whole session (the engine may run to keep the unit on), then run the "
    "same command again with --parked."
)

CHECKLIST = """\
Car checklist: do each of these in the car now and tell the agent the result.
A key press sent over adb is not proof; only the real control counts.
  1. Reverse camera: select reverse. The camera picture appears, and goes away when you leave reverse.
  2. Steering wheel buttons: press each one. Each does what it did before.
  3. Radio: play the radio and change station.
  4. Audio: play music. Sound comes from every speaker, through the amplifier if you have one.
  5. Bluetooth call: if you use it, make or receive a call. Both sides hear each other.
If any check fails, run `python3 tools/dash.py restore --last-batch` and say which check failed.
"""


def relative(path):
    full = os.path.abspath(path)
    if full.startswith(data.ROOT + os.sep):
        return os.path.relpath(full, data.ROOT).replace(os.sep, "/")
    return full


def check_allow(unit_list, allow):
    for name in allow:
        if not lists.valid_package(name):
            raise DashError(USAGE, "--allow takes one exact package name, not %r. There is no wildcard." % name)
        if name not in unit_list.packages:
            raise DashError(USAGE, "--allow %s: that package is not in the list being applied." % name)


def build_plan(snap, unit_list, allow=(), projection=True, earlier=()):
    listed = unit_list.packages
    classes = classify.classify(
        listed, snap["family"], snap["home_owner"], snap["home_claimants"], snap["keyboard"],
        listed=listed, projection=projection,
    )
    installed, disabled = set(snap["packages"]), set(snap["disabled"])
    failed_before = {e["package"] for e in earlier if e.get("result") in ("refused", "not disabled")}
    steps, fatal = [], []
    for name in listed:
        got = classes[name]
        allowed = classify.needs_allow(got.cls) and name in allow
        if not classify.can_disable(got.cls):
            fatal.append(name)
            steps.append(Step(name, "refused", got.cls, got.reason, False))
        elif classify.needs_allow(got.cls) and not allowed:
            steps.append(Step(name, "protected", got.cls, got.reason, False))
        elif name not in installed:
            steps.append(Step(name, "absent", got.cls, "Not installed on this unit.", False))
        elif name in disabled:
            steps.append(Step(name, "done", got.cls, "Already disabled.", allowed))
        elif name in failed_before:
            steps.append(Step(name, "left", got.cls, "The firmware would not disable it earlier; left on.", allowed))
        else:
            reason = unit_list.comments.get(name) or got.reason
            steps.append(Step(name, "disable", got.cls, reason, allowed))
    return steps, fatal


LABELS = {
    "disable": "will disable",
    "done": "already off",
    "protected": "kept, protected",
    "refused": "REFUSED",
    "absent": "not installed",
    "left": "left on",
}


def describe_plan(steps):
    lines = []
    for step in steps:
        extra = " (allowed with --allow)" if step.allowed else ""
        lines.append("  %-16s %s  [%s]%s" % (LABELS[step.action], step.package, step.cls, extra))
        if step.action in ("protected", "refused", "left"):
            lines.append("  %-16s   %s" % ("", step.reason))
        if step.action == "protected":
            lines.append("  %-16s   Only with evidence and the owner's agreement: --allow %s" % ("", step.package))
    return "\n".join(lines)


def fatal_message(fatal, steps):
    reasons = {s.package: "%s (%s): %s" % (s.package, s.cls, s.reason) for s in steps}
    return (
        "Refused: this list contains packages that are never disabled, and nothing was changed.\n"
        + "\n".join("  " + reasons[name] for name in fatal)
        + "\nRemove them from the list. No flag can override this."
    )


def prepare(device, env, list_path, allow, projection):
    unit_list = lists.load(list_path)
    check_allow(unit_list, allow)
    device.ensure_device()
    who = probe.identity(device)
    snap = probe.snapshot(device)
    rec = record.load(env, who["unit_id"])
    return unit_list, who, snap, rec


def plan(device, env, list_path, allow=(), projection=True, out=print):
    unit_list, who, snap, rec = prepare(device, env, list_path, allow, projection)
    steps, fatal = build_plan(snap, unit_list, allow, projection, rec["applied"] if rec else ())
    out("Plan for %s on %s (Android %s, family %s):" % (list_path, who["model"], who["android"], snap["family"]))
    out(describe_plan(steps))
    todo = [s for s in steps if s.action == "disable"]
    if fatal:
        raise DashError(REFUSED, fatal_message(fatal, steps))
    out("")
    out("%d to disable, in batches of at most %d. Nothing has been changed." % (len(todo), MAX_BATCH))
    return 0


def apply(device, env, list_path, parked=False, batch=MAX_BATCH, allow=(), projection=True, out=print, only=None):
    if not parked:
        raise DashError(REFUSED, PARKED)
    if not 1 <= batch <= MAX_BATCH:
        raise DashError(USAGE, "--batch must be between 1 and %d: small batches, each followed by the car checklist." % MAX_BATCH)
    unit_list, who, snap, rec = prepare(device, env, list_path, allow, projection)
    unit_id = who["unit_id"]
    if rec and record.reconcile(rec, set(snap["disabled"])):
        record.save(env, unit_id, rec)
    steps, fatal = build_plan(snap, unit_list, allow, projection, rec["applied"] if rec else ())
    if fatal:
        raise DashError(REFUSED, fatal_message(fatal, steps))
    skipped = [s for s in steps if s.action in ("protected", "left", "absent")]
    todo = [s for s in steps if s.action == "disable" and (only is None or s.package in only)]
    if not todo:
        out("Nothing left to disable from %s." % list_path)
        if skipped:
            out(describe_plan(skipped))
        return 0

    if rec is None:
        rec = record.new(who, snap)
    number = record.next_batch(rec)
    record.save(env, unit_id, rec)  # before the first change; stops the run if it cannot be written

    problems = []
    for step in todo[:batch]:
        entry = {
            "package": step.package, "batch": number, "at": record.now(), "list": relative(list_path),
            "verified": False, "result": "pending", "allowed": step.allowed,
        }
        # A package that came back after a restart gets a fresh entry in place of its old one.
        rec["applied"] = [e for e in rec["applied"] if e["package"] != step.package]
        rec["applied"].append(entry)
        record.save(env, unit_id, rec)
        result = device.run_shell("pm", "disable-user", "--user", "0", step.package)
        if result.code != 0:
            entry["result"] = "refused"
            said = (result.err or result.out).strip().splitlines()
            entry["detail"] = said[-1] if said else "no message"
            problems.append("%s: the unit refused to disable it (%s). It stays on." % (step.package, entry["detail"]))
        else:
            disabled = probe.parse_packages(device.shell("pm", "list", "packages", "-d"))
            if step.package in disabled:
                entry["result"], entry["verified"] = "disabled", True
            else:
                entry["result"] = "not disabled"
                problems.append("%s: the unit reported success but it is still enabled." % step.package)
        record.save(env, unit_id, rec)

    done = [e for e in rec["applied"] if e["batch"] == number and e["verified"]]
    out("Batch %d: disabled %d of %d." % (number, len(done), min(batch, len(todo))))
    for entry in rec["applied"]:
        if entry["batch"] == number:
            out("  %-13s %s" % ("disabled" if entry["verified"] else entry["result"], entry["package"]))
    if skipped:
        out("Not touched:")
        out(describe_plan(skipped))
    left = len(todo) - min(batch, len(todo))
    out("")
    out(CHECKLIST)
    if left:
        out("%d more to disable. After the checklist passes, run the same command again for the next batch." % left)
    else:
        out("That was the last batch for this list.")
    out("Record: %s" % record.path(env, unit_id))
    if problems:
        raise DashError(UNEXPECTED_STATE, "The unit did not end as expected:\n" + "\n".join("  " + p for p in problems))
    return 0

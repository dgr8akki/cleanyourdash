"""plan and apply: guard, then record, then disable one package per adb call and verify each."""
import collections

from . import classify, lists, probe, record
from .errors import REFUSED, USAGE, DashError

MAX_BATCH = 5
Step = collections.namedtuple("Step", "package action cls reason allowed")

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

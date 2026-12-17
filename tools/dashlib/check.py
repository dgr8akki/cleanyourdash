"""check: compare the unit with the applied list, for use after a firmware update."""
from . import apply as applying
from .errors import REFUSED, UNEXPECTED_STATE, DashError


def check(device, env, list_path, fix=False, parked=False, allow=(), projection=True, out=print):
    if fix and not parked:
        raise DashError(REFUSED, applying.PARKED.replace("apply changes", "check --fix changes"))
    unit_list, who, snap, rec = applying.prepare(device, env, list_path, allow, projection)
    steps, fatal = applying.build_plan(snap, unit_list, allow, projection, rec["applied"] if rec else ())
    if fatal:
        raise DashError(REFUSED, applying.fatal_message(fatal, steps))
    disabled = set(snap["disabled"])
    listed = set(unit_list.packages)
    came_back = [
        e["package"] for e in (rec["applied"] if rec else ())
        if e.get("result") == "disabled" and e["package"] not in disabled and e["package"] in listed
    ]
    not_yet = [s.package for s in steps if s.action == "disable" and s.package not in came_back]

    if came_back:
        out("These came back (enabled again, often by a firmware update or at start up):")
        for name in came_back:
            out("  %s" % name)
    else:
        out("The unit matches the record: everything apply disabled from this list is still disabled.")
    if not_yet:
        out("In the list but not disabled yet (run apply to continue):")
        for name in not_yet:
            out("  %s" % name)

    if not came_back:
        return 0
    if not fix:
        out("If they come back at every start, note them in the list instead of disabling them again.")
        return UNEXPECTED_STATE
    return applying.apply(device, env, list_path, parked, applying.MAX_BATCH, allow, projection, out, only=set(came_back))

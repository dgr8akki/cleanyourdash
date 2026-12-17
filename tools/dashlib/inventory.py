"""inventory: classify every package on the unit, or in a saved package list."""
from . import classify

ORDER = classify.CLASSES


def inventory(snap, projection=True, listed=()):
    result = classify.classify(
        snap["packages"], snap["family"], snap["home_owner"], snap["home_claimants"],
        snap["keyboard"], listed=listed, projection=projection,
    )
    disabled = set(snap["disabled"])
    return {
        "family": snap["family"],
        "home": snap["home"],
        "projection": projection,
        "packages": [
            {"package": name, "class": got.cls, "reason": got.reason, "enabled": name not in disabled}
            for name, got in sorted(result.items())
        ],
    }


def describe(report):
    lines = ["Board family: %s. Home: %s." % (report["family"], report["home"] or "unknown"), ""]
    for cls in ORDER:
        rows = [p for p in report["packages"] if p["class"] == cls]
        if not rows:
            continue
        lines.append("%s (%d): %s" % (cls, len(rows), classify.DESCRIPTIONS[cls]))
        for row in rows:
            state = "" if row["enabled"] else "  [already disabled]"
            detail = "" if cls in ("core", "unknown", "listed") else "  - " + row["reason"]
            lines.append("  %s%s%s" % (row["package"], state, detail))
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"

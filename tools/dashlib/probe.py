"""probe: what the unit is, read only."""
import hashlib
import os
import re

from . import data

HOME_QUERY = ("--brief", "-a", "android.intent.action.MAIN", "-c", "android.intent.category.HOME")

# The Android release for each SDK level. The SDK level cannot be dressed up the way the
# release string on the Settings page often is, so it is the true version.
SDK_RELEASE = {
    21: "5.0", 22: "5.1", 23: "6.0", 24: "7.0", 25: "7.1", 26: "8.0", 27: "8.1", 28: "9",
    29: "10", 30: "11", 31: "12", 32: "12L", 33: "13", 34: "14", 35: "15", 36: "16",
}


def parse_packages(text):
    """`pm list packages` output to a sorted list of names (handles the -f form too)."""
    names = []
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("package:"):
            names.append(line[len("package:"):].rsplit("=", 1)[-1])
    return sorted(set(names))


def parse_getprop(text):
    props = {}
    for line in text.splitlines():
        match = re.match(r"^\[(.*?)\]: \[(.*)\]$", line.strip())
        if match:
            props[match.group(1)] = match.group(2)
    return props


def parse_settings(text):
    table = {}
    for line in text.splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            table[key.strip()] = value.strip()
    return table


def components(text):
    return [word for line in text.splitlines() for word in line.split() if "/" in word and "=" not in word]


def detect_family(package_names, families=None):
    """The board family, from what the unit runs. Never from the brand."""
    families = families or data.families()
    names = set(package_names)
    for family in families["families"]:
        rule = family["recognised_by"]
        if "package" in rule and rule["package"] in names:
            return family["id"]
        if "contains" in rule and any(rule["contains"] in name for name in names):
            return family["id"]
    return families["fallback"]


def projection_bridges(package_names, rules=None):
    rules = rules or data.protected()
    found = set()
    for rule in rules.get("link", []):
        pattern = re.compile(rule["pattern"])
        found.update(name for name in package_names if pattern.search(name))
    return sorted(found)


def unit_id(fingerprint):
    return hashlib.sha256(fingerprint.encode("utf-8")).hexdigest()[:12]


def parse_home(resolved, queried):
    home = components(resolved)
    home = home[-1] if home else ""
    owner = home.split("/")[0] if home else None
    if owner == "android":  # the chooser: no default Home is set
        owner = None
    return home, owner, sorted({c.split("/")[0] for c in components(queried)})


def read_home(device):
    return parse_home(
        device.shell("cmd", "package", "resolve-activity", *HOME_QUERY),
        device.shell("cmd", "package", "query-activities", *HOME_QUERY),
    )


def snapshot(device):
    """What the classifier needs, read from the unit."""
    device.ensure_device()
    packages = parse_packages(device.shell("pm", "list", "packages"))
    secure = parse_settings(device.shell("settings", "list", "secure"))
    home, owner, claimants = read_home(device)
    return {
        "packages": packages,
        "disabled": parse_packages(device.shell("pm", "list", "packages", "-d")),
        "family": detect_family(packages),
        "home": home,
        "home_owner": owner,
        "home_claimants": claimants,
        "keyboard": secure.get("default_input_method", "").split("/")[0] or None,
    }


def snapshot_from_file(path):
    """The same, offline: from a saved package list, using the rest of its backup when present."""

    def sibling(name):
        other = os.path.join(os.path.dirname(os.path.abspath(path)), name)
        if os.path.isfile(other):
            with open(other, encoding="utf-8") as handle:
                return handle.read()
        return ""

    with open(path, encoding="utf-8") as handle:
        packages = parse_packages(handle.read())
    home, owner, claimants = parse_home(sibling("home.txt"), sibling("home-claimants.txt"))
    secure = parse_settings(sibling("settings-secure.txt"))
    return {
        "packages": packages,
        "disabled": parse_packages(sibling("disabled.txt")),
        "family": detect_family(packages),
        "home": home,
        "home_owner": owner,
        "home_claimants": claimants,
        "keyboard": secure.get("default_input_method", "").split("/")[0] or None,
    }


def identity(device, props=None):
    """Who the unit is, from its properties: never a serial number."""
    props = props if props is not None else parse_getprop(device.shell("getprop"))
    sdk = int(props.get("ro.build.version.sdk", "0") or 0)
    claimed = props.get("ro.build.version.release", "")
    return {
        "unit_id": unit_id(props.get("ro.build.fingerprint", "")),
        "model": props.get("ro.product.model", ""),
        "brand": props.get("ro.product.brand", ""),
        "android": SDK_RELEASE.get(sdk, claimed),
        "android_claimed": claimed,
        "sdk": sdk,
        "build": props.get("ro.build.id", ""),
        "platform": props.get("ro.board.platform", ""),
    }


def probe(device):
    device.ensure_device()
    info = identity(device)
    snap = snapshot(device)
    screen = ""
    for line in device.shell("wm", "size").splitlines():
        if ":" in line:
            screen = line.split(":", 1)[1].strip()  # the override line, if any, comes last
    memory_mb = 0
    for line in device.shell("cat", "/proc/meminfo").splitlines():
        if line.startswith("MemTotal:"):
            memory_mb = int(line.split()[1]) // 1024
    info.update({
        "memory_mb": memory_mb,
        "screen": screen,
        "family": snap["family"],
        "home": snap["home"],
        "home_owner": snap["home_owner"],
        "home_claimants": snap["home_claimants"],
        "projection": projection_bridges(snap["packages"]),
        "keyboard": snap["keyboard"],
        "packages": len(snap["packages"]),
    })
    return info


def describe(info):
    lines = [
        "Unit:       %s %s (board family: %s)" % (info["brand"], info["model"], info["family"]),
        "Android:    %s (SDK %d), build %s" % (info["android"], info["sdk"], info["build"]),
    ]
    if info["android_claimed"] and info["android_claimed"] != info["android"]:
        lines.append(
            "            Its Settings page claims Android %s; it really runs Android %s."
            % (info["android_claimed"], info["android"])
        )
    lines += [
        "Platform:   %s, %.1f GB memory, screen %s" % (info["platform"], info["memory_mb"] / 1024.0, info["screen"]),
        "Home:       %s (also answering Home: %s)" % (info["home"] or "not set", ", ".join(info["home_claimants"]) or "none"),
        "Keyboard:   %s" % (info["keyboard"] or "none"),
        "Projection: %s" % (", ".join(info["projection"]) or "no phone projection bridge found"),
        "Packages:   %d installed" % info["packages"],
    ]
    return "\n".join(lines)

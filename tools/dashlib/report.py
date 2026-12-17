"""report: a sanitised unit.json draft and package list for a contribution, and the units table."""
import json
import os
import re

from . import data, probe, sanitise
from .errors import REFUSED, DashError

KEYS = ("schema", "id", "family", "chip", "android", "sdk", "build", "mcu", "screen", "car", "projection", "checks")
OWNER_FIELDS = ("chip", "mcu", "car", "projection")
CHECKS = ("reverse_camera", "steering_wheel_keys", "radio", "bluetooth_call", "audio_output", "phone_projection", "restart")
RESULTS = ("pass", "fail", "not_fitted")
ID = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)+$")
DATE = re.compile(r"^\d{4}-\d\d-\d\d$")
SCREEN = re.compile(r"^\d+x\d+$")


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "unknown"


def validate(unit, draft=False):
    """Problems with a unit.json, as plain sentences. Empty means valid."""
    problems = []
    families = [f["id"] for f in data.families()["families"]] + [data.families()["fallback"]]
    missing = [k for k in KEYS if k not in unit]
    extra = [k for k in unit if k not in KEYS]
    if missing:
        problems.append("missing fields: %s" % ", ".join(missing))
    if extra:
        problems.append("fields that do not belong: %s" % ", ".join(extra))
    if unit.get("schema") != 1:
        problems.append("schema must be 1")
    if not isinstance(unit.get("id"), str) or not ID.match(unit.get("id", "")):
        problems.append("id must be lower case words joined by hyphens, like fyt-uis7865-toyota-chr")
    elif not draft and not unit["id"].startswith("%s-" % unit.get("family")):
        problems.append("id must start with the family")
    if unit.get("family") not in families:
        problems.append("family must be one of %s" % ", ".join(families))
    sdk = unit.get("sdk")
    if not isinstance(sdk, int) or isinstance(sdk, bool):
        problems.append("sdk must be a whole number")
    android = unit.get("android")
    if not isinstance(android, str) or not android:
        problems.append("android must be the true Android version, such as \"14\"")
    elif isinstance(sdk, int) and sdk in probe.SDK_RELEASE and probe.SDK_RELEASE[sdk] != android:
        problems.append("android %s does not match SDK %d (Android %s)" % (android, sdk, probe.SDK_RELEASE[sdk]))
    if not isinstance(unit.get("build"), str) or not unit.get("build"):
        problems.append("build must be the build number")
    if not isinstance(unit.get("screen"), str) or not SCREEN.match(unit.get("screen", "")):
        problems.append("screen must look like 1280x720")
    for key in OWNER_FIELDS:
        value = unit.get(key)
        if not isinstance(value, str) or (not draft and not value.strip()):
            problems.append("%s must be filled in" % key)
    checks = unit.get("checks")
    if not isinstance(checks, dict):
        problems.append("checks must be an object")
    else:
        for name, value in checks.items():
            if name not in CHECKS:
                problems.append("unknown check %r; known checks are %s" % (name, ", ".join(CHECKS)))
            elif not isinstance(value, dict) or value.get("result") not in RESULTS or not DATE.match(str(value.get("date", ""))):
                problems.append("check %s needs a result (%s) and a date (YYYY-MM-DD)" % (name, ", ".join(RESULTS)))
    return problems


def build(device, env):
    """The draft, the package list and where they go."""
    device.ensure_device()
    props = probe.parse_getprop(device.shell("getprop"))
    info = probe.probe(device)
    disabled = set(probe.parse_packages(device.shell("pm", "list", "packages", "-d")))
    names = probe.parse_packages(device.shell("pm", "list", "packages"))
    settings = {}
    for table in ("global", "secure", "system"):
        settings.update(probe.parse_settings(device.shell("settings", "list", table)))
    draft = {
        "schema": 1,
        "id": "%s-%s-your-car" % (info["family"], slug(info["platform"])),
        "family": info["family"],
        "chip": "",
        "android": info["android"],
        "sdk": info["sdk"],
        "build": info["build"],
        "mcu": "",
        "screen": info["screen"],
        "car": "",
        "projection": "",
        "checks": {},
    }
    packages = "".join("%s%s\n" % (n, "  # disabled" if n in disabled else "") for n in names)
    secrets = sanitise.secrets_from(props, settings)
    unit_text = sanitise.clean(json.dumps(draft, indent=2) + "\n", secrets)
    packages = sanitise.clean(packages, secrets)
    for text in (unit_text, packages):
        if sanitise.find(text, allow_documentation=False):
            raise DashError(REFUSED, "The report still held an identifier after cleaning, so nothing was written.")
    return info, unit_text, packages


def report(device, env, out=None, say=print):
    info, unit_text, packages = build(device, env)
    if out is None:
        out = os.path.join(data.unit_dir(env, info["unit_id"]), "report", "unit.json")
    folder = os.path.dirname(os.path.abspath(out))
    os.makedirs(folder, exist_ok=True)
    with open(out, "w", encoding="utf-8") as handle:
        handle.write(unit_text)
    with open(os.path.join(folder, "packages.txt"), "w", encoding="utf-8") as handle:
        handle.write(packages)
    say("Draft unit record: %s" % out)
    say("Package list:      %s" % os.path.join(folder, "packages.txt"))
    say("Fill in id, chip, mcu, car and projection, record the car checks, then follow "
        "docs/workflows/unit-list.md. Nothing in these files identifies the unit or its owner.")
    return 0


def units(folder):
    found = []
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        path = os.path.join(folder, name, "unit.json")
        if os.path.isfile(path):
            with open(path, encoding="utf-8") as handle:
                found.append(json.load(handle))
    return found


def checks_summary(checks):
    if not checks:
        return "not recorded yet"
    results = [c.get("result") for c in checks.values()]
    text = "%d of %d passed" % (results.count("pass"), len(CHECKS))
    if results.count("fail"):
        text += ", %d failed" % results.count("fail")
    if results.count("not_fitted"):
        text += ", %d not fitted" % results.count("not_fitted")
    return text


def rows(folder=None, prefix=""):
    """One Markdown table row per unit, linking to its folder through prefix."""
    folder = folder or os.path.join(data.ROOT, "units")
    names = {f["id"]: f["name"] for f in data.families()["families"]}
    return [
        "| [%s](%s%s/) | %s | %s | %s (SDK %s) | %s | %s | %s | %s | %s |" % (
            unit["id"], prefix, unit["id"], names.get(unit["family"], unit["family"]), unit["chip"],
            unit["android"], unit["sdk"], unit["build"], unit["screen"], unit["car"],
            unit["projection"], checks_summary(unit["checks"]),
        )
        for unit in units(folder)
    ]


HEADER = [
    "| Unit | Family | Chip | Android | Build | Screen | Car | Phone projection | Car checks |",
    "|---|---|---|---|---|---|---|---|---|",
]


def table(folder=None):
    lines = [
        "# Supported units",
        "",
        "Every unit here has a folder with its record (`unit.json`), its list (`debloat.txt`) and",
        "notes. Lists are organised by board family and chip; the car is a note.",
        "",
        "This page is generated by `python3 tools/dash.py report --table`. Do not edit it by hand.",
        "",
    ] + HEADER + (rows(folder) or ["| none yet | | | | | | | | |"])
    lines += ["", "To add yours, follow [the unit list workflow](../docs/workflows/unit-list.md)."]
    return "\n".join(lines) + "\n"

"""backup: save everything needed to see and undo what changes, before anything changes."""
import datetime
import hashlib
import json
import os

from . import data, probe
from .errors import USAGE, DashError


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def backup(device, env, out=None):
    info = probe.probe(device)
    if out is None:
        stamp = now().replace(":", "").replace("-", "")
        out = os.path.join(data.unit_dir(env, info["unit_id"]), "backups", stamp)
    if os.path.exists(out) and os.listdir(out):
        raise DashError(USAGE, "%s already holds a backup. Choose another folder with --out." % out)
    files = {
        "packages.txt": device.shell("pm", "list", "packages", "-f"),
        "enabled.txt": device.shell("pm", "list", "packages", "-e"),
        "disabled.txt": device.shell("pm", "list", "packages", "-d"),
        "getprop.txt": device.shell("getprop"),
        "settings-global.txt": device.shell("settings", "list", "global"),
        "settings-secure.txt": device.shell("settings", "list", "secure"),
        "settings-system.txt": device.shell("settings", "list", "system"),
        "home.txt": device.shell("cmd", "package", "resolve-activity", *probe.HOME_QUERY),
        "home-claimants.txt": device.shell("cmd", "package", "query-activities", *probe.HOME_QUERY),
        "probe.json": json.dumps(info, indent=2, sort_keys=True) + "\n",
    }
    os.makedirs(out, exist_ok=True)
    manifest = {"schema": 1, "created": now(), "unit_id": info["unit_id"], "files": {}}
    for name, text in sorted(files.items()):
        raw = text.encode("utf-8")
        with open(os.path.join(out, name), "wb") as handle:
            handle.write(raw)
        manifest["files"][name] = hashlib.sha256(raw).hexdigest()
    with open(os.path.join(out, "manifest.json"), "w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2, sort_keys=True)
        handle.write("\n")
    return out

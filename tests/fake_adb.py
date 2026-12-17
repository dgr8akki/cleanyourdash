#!/usr/bin/env python3
"""A stand in for the adb binary, driven by a JSON state file.

Point DASH_ADB at this file and FAKE_UNIT_STATE at a state file copied from a fixture
in tests/fixtures/. Every call is appended to the state's "log" so tests can see exactly
what was sent. Unknown commands fail loudly, so a wrong command never passes by accident.

Fault switches live under "faults" in the state file:
  refuse_disable      list of packages that answer disable-user with a SecurityException
  silent_noop         list of packages that report success and stay enabled
  reenable_on_reboot  list of packages that come back enabled after reboot
  drop_after          the connection is lost after this many calls (0: no device at all)
  unauthorized        true: the device shows as unauthorized
  offline             true: the device shows as offline
"""
import json
import os
import sys

SHELL_UNSAFE = set(";&|`$<>()\\\"'\n")


def load(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def save(path, state):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(state, handle, indent=2, sort_keys=True)
    os.replace(tmp, path)


def out(text=""):
    if text:
        sys.stdout.write(text if text.endswith("\n") else text + "\n")


def err(text):
    sys.stderr.write(text if text.endswith("\n") else text + "\n")


def package(state, name):
    for pkg in state["packages"]:
        if pkg["name"] == name:
            return pkg
    return None


class Fake:
    def __init__(self, state):
        self.state = state
        self.faults = state.setdefault("faults", {})

    # adb level -----------------------------------------------------------------

    def connected(self):
        drop_after = self.faults.get("drop_after")
        if drop_after is None:
            return True
        return self.state.get("calls", 0) <= drop_after

    def device_state(self):
        if self.faults.get("unauthorized"):
            return "unauthorized"
        if self.faults.get("offline"):
            return "offline"
        return "device"

    def run(self, argv):
        serial = None
        if argv[:1] == ["-s"]:
            if len(argv) < 2:
                err("adb: -s requires an argument")
                return 1
            serial, argv = argv[1], argv[2:]
        if not argv:
            err("adb: no command")
            return 1
        command, rest = argv[0], argv[1:]

        if command == "devices":
            out("List of devices attached")
            if self.connected():
                out("%s\t%s" % (self.state["serial"], self.device_state()))
            out("")
            return 0
        if command == "connect":
            target = rest[0] if rest else ""
            if ":" not in target:
                target += ":5555"
            if self.connected() and target == self.state["serial"]:
                out("already connected to %s" % target)
                return 0
            err("failed to connect to '%s': Connection refused" % target)
            return 1
        if command == "disconnect":
            out("disconnected")
            return 0

        if not self.connected():
            if self.state.get("calls", 0) > 1 and self.faults.get("drop_after", 0) > 0:
                err("error: closed")
            else:
                err("error: no devices/emulators found")
            return 1
        if serial is not None and serial != self.state["serial"]:
            err("error: device '%s' not found" % serial)
            return 1
        if self.device_state() == "unauthorized":
            err("error: device unauthorized.\nThis adb server's $ADB_VENDOR_KEYS is not set")
            return 1
        if self.device_state() == "offline":
            err("error: device offline")
            return 1
        if command == "shell":
            return self.shell(rest)
        err("fake_adb: unsupported adb command: %s" % command)
        return 127

    # shell level ---------------------------------------------------------------

    def shell(self, args):
        if not args:
            err("fake_adb: interactive shell is not supported")
            return 127
        for arg in args:
            if SHELL_UNSAFE.intersection(arg):
                err("fake_adb: refused shell metacharacters in %r" % arg)
                return 126
        words = " ".join(args).split()
        head = words[0]
        if head == "pm":
            return self.pm(words[1:])
        if head == "getprop":
            return self.getprop(words[1:])
        if head == "settings" and len(words) == 3 and words[1] == "list":
            table = self.state.get("settings", {}).get(words[2])
            if table is None:
                err("Invalid namespace '%s'" % words[2])
                return 255
            for key in sorted(table):
                out("%s=%s" % (key, table[key]))
            return 0
        if head == "cmd" and words[1:2] == ["package"]:
            return self.cmd_package(words[2:])
        if head == "dumpsys" and words[1:2] == ["package"] and len(words) == 3:
            return self.dumpsys(words[2])
        if words == ["wm", "size"]:
            out("Physical size: %s" % self.state["screen"])
            return 0
        if words == ["cat", "/proc/meminfo"]:
            out("MemTotal:       %d kB" % self.state["mem_kb"])
            out("MemFree:        123456 kB")
            return 0
        if words == ["reboot"]:
            for name in self.faults.get("reenable_on_reboot", []):
                pkg = package(self.state, name)
                if pkg:
                    pkg["enabled"] = True
            self.state["reboots"] = self.state.get("reboots", 0) + 1
            return 0
        err("fake_adb: unsupported shell command: %s" % " ".join(words))
        return 127

    def pm(self, words):
        if words[:2] == ["list", "packages"]:
            flags = set()
            filt = None
            for word in words[2:]:
                if word.startswith("-"):
                    flags.add(word)
                else:
                    filt = word
            for pkg in sorted(self.state["packages"], key=lambda p: p["name"]):
                if "-d" in flags and pkg["enabled"]:
                    continue
                if "-e" in flags and not pkg["enabled"]:
                    continue
                if filt and filt not in pkg["name"]:
                    continue
                if "-f" in flags:
                    out("package:%s=%s" % (pkg["path"], pkg["name"]))
                else:
                    out("package:%s" % pkg["name"])
            return 0
        if len(words) == 4 and words[0] in ("disable-user", "enable") and words[1:3] == ["--user", "0"]:
            name = words[3]
            pkg = package(self.state, name)
            if pkg is None:
                err("Exception occurred while executing '%s':" % words[0])
                err("java.lang.IllegalArgumentException: Unknown package: %s" % name)
                return 255
            if words[0] == "disable-user":
                if name in self.faults.get("refuse_disable", []):
                    err("Exception occurred while executing 'disable-user':")
                    err("java.lang.SecurityException: Shell cannot change component state for %s to 3" % name)
                    return 255
                if name not in self.faults.get("silent_noop", []):
                    pkg["enabled"] = False
                out("Package %s new state: disabled-user" % name)
                return 0
            pkg["enabled"] = True
            out("Package %s new state: enabled" % name)
            return 0
        err("fake_adb: unsupported pm command: pm %s" % " ".join(words))
        return 127

    def getprop(self, words):
        props = self.state["props"]
        if not words:
            for key in sorted(props):
                out("[%s]: [%s]" % (key, props[key]))
            return 0
        out(props.get(words[0], ""))
        return 0

    def home_claimants(self):
        return [
            "%s/%s" % (pkg["name"], pkg["home_activity"])
            for pkg in self.state["packages"]
            if pkg.get("home_activity") and pkg["enabled"]
        ]

    def cmd_package(self, words):
        home_query = words[1:] == [
            "--brief", "-a", "android.intent.action.MAIN", "-c", "android.intent.category.HOME"
        ]
        if words[:1] == ["resolve-activity"] and home_query:
            out("priority=0 preferredOrder=0 match=0x108000 specificIndex=-1 isDefault=true")
            out(self.state["home"])
            return 0
        if words[:1] == ["query-activities"] and home_query:
            claimants = self.home_claimants()
            out("%d activities found:" % len(claimants))
            for component in claimants:
                out("  %s" % component)
            return 0
        err("fake_adb: unsupported cmd package: %s" % " ".join(words))
        return 127

    def dumpsys(self, name):
        pkg = package(self.state, name)
        if pkg is None:
            out("Unable to find package: %s" % name)
            return 0
        out("Packages:")
        out("  Package [%s] (0f00d):" % name)
        out("    codePath=%s" % os.path.dirname(pkg["path"]))
        out("    versionName=%s" % pkg.get("version", "1.0"))
        if pkg.get("label"):
            out("    label=%s" % pkg["label"])
        out("    requested permissions:")
        for perm in pkg.get("permissions", []):
            out("      %s" % perm)
        if pkg.get("services"):
            out("    services:")
            for service in pkg["services"]:
                out("      %s/%s" % (name, service))
        out("    User 0: installed=true hidden=false stopped=false enabled=%d" % (0 if pkg["enabled"] else 3))
        return 0


def main(argv):
    path = os.environ.get("FAKE_UNIT_STATE")
    if not path:
        err("fake_adb: FAKE_UNIT_STATE is not set")
        return 1
    state = load(path)
    state["calls"] = state.get("calls", 0) + 1
    state.setdefault("log", []).append(argv)
    code = Fake(state).run(argv)
    save(path, state)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

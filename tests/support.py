"""Shared helpers: a simulated head unit for each test, and a way to run dash.py."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

TESTS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TESTS)
TOOLS = os.path.join(ROOT, "tools")
DASH = os.path.join(TOOLS, "dash.py")
FAKE_ADB = os.path.join(TESTS, "fake_adb.py")
FIXTURES = os.path.join(TESTS, "fixtures")

if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)


class FakeUnit:
    """A temporary copy of a fixture, with the environment that points dash.py at it."""

    def __init__(self, fixture="fyt-android14-1280x720", faults=None):
        self.dir = tempfile.mkdtemp(prefix="dash-test-")
        self.path = os.path.join(self.dir, "unit.state.json")
        shutil.copy(os.path.join(FIXTURES, fixture + ".json"), self.path)
        self.home = os.path.join(self.dir, "home")
        if faults:
            self.update(lambda s: s["faults"].update(faults))

    def cleanup(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def env(self, **extra):
        env = dict(os.environ)
        env.pop("DASH_SERIAL", None)
        env.update({"DASH_ADB": FAKE_ADB, "FAKE_UNIT_STATE": self.path, "DASH_HOME": self.home})
        env.update({k: v for k, v in extra.items() if v is not None})
        return env

    def state(self):
        with open(self.path, encoding="utf-8") as handle:
            return json.load(handle)

    def update(self, change):
        state = self.state()
        change(state)
        with open(self.path, "w", encoding="utf-8") as handle:
            json.dump(state, handle)

    def enabled(self, name):
        for pkg in self.state()["packages"]:
            if pkg["name"] == name:
                return pkg["enabled"]
        raise KeyError(name)

    def disabled_set(self):
        return {p["name"] for p in self.state()["packages"] if not p["enabled"]}

    def log(self):
        return self.state()["log"]

    def shell_log(self):
        """Every shell call, as the list of words after `shell`."""
        calls = []
        for argv in self.log():
            if argv[:1] == ["-s"]:
                argv = argv[2:]
            if argv[:1] == ["shell"]:
                calls.append(argv[1:])
        return calls

    def dash(self, *args, **env):
        return subprocess.run(
            [sys.executable, DASH] + list(args),
            capture_output=True, text=True, env=self.env(**env), cwd=ROOT,
        )


def read_text(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as handle:
        return handle.read()


SEVEN = [
    "com.example.appstore", "com.example.weather", "com.example.adservice", "com.example.logcollector",
    "com.example.browser", "com.example.gallery", "com.example.calculator",
]


def write_list(directory, packages, keep=(), name="debloat.txt"):
    path = os.path.join(directory, name)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("# Unit: test unit\n\n")
        for package in packages:
            handle.write("%s  # test package; evidence: fixture\n" % package)
        for package in keep:
            handle.write("#keep %s  # kept on purpose\n" % package)
    return path


def record_path(unit):
    """The one record.json under the unit's DASH_HOME, or None."""
    if not os.path.isdir(unit.home):
        return None
    for unit_id in os.listdir(unit.home):
        path = os.path.join(unit.home, unit_id, "record.json")
        if os.path.isfile(path):
            return path
    return None


def load_record(unit):
    with open(record_path(unit), encoding="utf-8") as handle:
        return json.load(handle)


CHANGES = (["pm", "disable-user"], ["pm", "enable"], ["reboot"])


def changes(unit):
    return [w for w in unit.shell_log() if any(w[: len(c)] == c for c in CHANGES)]

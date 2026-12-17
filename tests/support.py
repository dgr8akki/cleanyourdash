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

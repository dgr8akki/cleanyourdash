"""The only place that runs adb. One command per call, never a chained shell line."""
import collections
import os
import re
import subprocess
import sys

from .errors import CONNECTION, UNEXPECTED_STATE, USAGE, DashError

# Every word sent to the unit must match this. It allows package names, paths, flags,
# intents and setting names, and rules out anything a shell would treat as syntax.
SAFE_WORD = re.compile(r"^[A-Za-z0-9._:/=+@,%-]+$")
TIMEOUT = 60

ShellResult = collections.namedtuple("ShellResult", "code out err")

NO_DEVICE = (
    "No head unit found. Connect over Wi-Fi with `adb connect <unit address>:5555`, or "
    "plug in a USB cable, then try again. docs/connecting.md shows each step."
)
UNAUTHORIZED = (
    "The head unit has not allowed this computer yet. Look at the unit's screen, tick "
    "\"Always allow\" and press Allow on the \"Allow debugging?\" prompt, then try again."
)
OFFLINE = (
    "The head unit is connected but offline. Switch debugging off and on again in the "
    "unit's Developer options, reconnect, then try again."
)
LOST = (
    "The connection to the head unit was lost. Reconnect and run the same command "
    "again. Nothing is lost: the record of changes is kept on this computer."
)
MANY = (
    "More than one device is connected. Set DASH_SERIAL to the one you mean, for "
    "example DASH_SERIAL=192.0.2.10:5555."
)


def classify_failure(text):
    """Map adb's own error text to a plain message, or None when it is not a connection problem."""
    low = text.lower()
    if "unauthorized" in low or "authorizing" in low:
        return UNAUTHORIZED
    if "offline" in low:
        return OFFLINE
    if "error: closed" in low or "connection reset" in low or "protocol fault" in low or "broken pipe" in low:
        return LOST
    if "no devices" in low or ("not found" in low and "device" in low):
        return NO_DEVICE
    if "more than one" in low:
        return MANY
    return None


class Adb:
    def __init__(self, env=None):
        env = os.environ if env is None else env
        self.binary = env.get("DASH_ADB") or "adb"
        self.serial = env.get("DASH_SERIAL") or None
        self.env = dict(env)
        self.calls = 0

    def command(self, args):
        base = [self.binary]
        if self.binary.endswith(".py"):
            base = [sys.executable, self.binary]
        if self.serial and args[:1] not in (["devices"], ["connect"]):
            base += ["-s", self.serial]
        return base + list(args)

    def _run(self, args):
        try:
            proc = subprocess.run(
                self.command(args), capture_output=True, encoding="utf-8", errors="replace",
                timeout=TIMEOUT, env=self.env,
            )
        except FileNotFoundError:
            raise DashError(
                CONNECTION,
                "adb was not found. Install Android platform tools, or set DASH_ADB to "
                "the path of the adb program.",
            )
        except subprocess.TimeoutExpired:
            raise DashError(CONNECTION, LOST)
        self.calls += 1
        return ShellResult(proc.returncode, proc.stdout, proc.stderr)

    def devices(self):
        result = self._run(["devices"])
        found = []
        for line in result.out.splitlines()[1:]:
            parts = line.split()
            if len(parts) >= 2:
                found.append((parts[0], parts[1]))
        return found

    def ensure_device(self):
        """Stop with exit 2 unless exactly the target device is ready."""
        found = self.devices()
        if self.serial:
            found = [d for d in found if d[0] == self.serial]
        if not found:
            raise DashError(CONNECTION, NO_DEVICE)
        if len(found) > 1:
            raise DashError(CONNECTION, MANY)
        state = found[0][1]
        if state == "unauthorized":
            raise DashError(CONNECTION, UNAUTHORIZED)
        if state != "device":
            raise DashError(CONNECTION, OFFLINE)

    def connect(self, target):
        result = self._run(["connect", target])
        return result.code == 0 and "connected" in result.out

    def run_shell(self, *words):
        """Run one command on the unit. Connection problems raise; other failures are returned."""
        if not words:
            raise DashError(USAGE, "No command given.")
        for word in words:
            if not SAFE_WORD.match(word):
                raise DashError(
                    USAGE,
                    "Refused to send %r to the unit: only one plain command per call is "
                    "allowed." % word,
                )
        result = self._run(["shell"] + list(words))
        if result.code != 0:
            message = classify_failure(result.err)
            if message:
                raise DashError(CONNECTION, message)
        return result

    def shell(self, *words):
        """Run one command and return its output; any failure stops with a plain message."""
        result = self.run_shell(*words)
        if result.code != 0:
            raise DashError(
                UNEXPECTED_STATE,
                "The unit did not accept `%s`: %s" % (" ".join(words), (result.err or result.out).strip()),
            )
        return result.out

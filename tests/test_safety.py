"""The tool's own source: the only commands it can ever send to a unit."""
import ast
import os
import unittest

from support import TOOLS

LIBRARY = os.path.join(TOOLS, "dashlib")

READ_ONLY = (
    ("pm", "list", "packages"), ("getprop",), ("settings", "list"), ("wm", "size"),
    ("cat", "/proc/meminfo"), ("cmd", "package", "resolve-activity"), ("cmd", "package", "query-activities"),
)
CHANGES = (("pm", "disable-user", "--user", "0"), ("pm", "enable", "--user", "0"))
NEVER = ("uninstall", "reboot", "keyevent", "input ", "am start", "monkey", "su ", "flash", "mcu", "setprop")


def modules():
    for name in sorted(os.listdir(LIBRARY)):
        if name.endswith(".py"):
            with open(os.path.join(LIBRARY, name), encoding="utf-8") as handle:
                yield name, ast.parse(handle.read())


def shell_calls():
    """The leading literal words of every shell call in the library."""
    for name, tree in modules():
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ("shell", "run_shell"):
                words = []
                for arg in node.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        words.append(arg.value)
                    else:
                        break
                if words:  # calls that only forward their arguments, like adb.shell(*words), are skipped
                    yield name, tuple(words)


class SourceTest(unittest.TestCase):
    def test_only_disable_and_enable_change_the_unit(self):
        calls = list(shell_calls())
        self.assertGreater(len(calls), 10)
        changing = set()
        for name, words in calls:
            if any(words[: len(c)] == c for c in CHANGES):
                changing.add(words[:4])
                continue
            self.assertTrue(any(words[: len(r)] == r for r in READ_ONLY), "%s sends %s" % (name, words))
        self.assertEqual(changing, set(CHANGES))

    def test_never_uninstalls_reboots_injects_input_or_starts_an_app(self):
        for name, tree in modules():
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    for arg in node.args:
                        if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                            for word in NEVER:
                                if arg.value.lower().strip() == word.strip() or arg.value.lower().startswith(word):
                                    self.fail("%s passes %r to a call" % (name, arg.value))


if __name__ == "__main__":
    unittest.main()

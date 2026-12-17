"""M7 and M8: the documents are true to the tool and to each other."""
import os
import re
import unittest

from support import ROOT

from dashlib import cli, report

FENCE = re.compile(r"^(`{3,})[^\n]*\n.*?^\1\s*$", re.S | re.M)
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
COMMAND = re.compile(r"tools/dash\.py\s+([a-z][a-z-]*)")


def markdown_files():
    for top, dirs, names in os.walk(ROOT):
        dirs[:] = [d for d in dirs if not d.startswith(".") or d == ".github"]
        for name in names:
            if name.endswith(".md"):
                yield os.path.join(top, name)


def text(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def commands():
    parser = cli.build_parser()
    for action in parser._actions:
        if action.choices and isinstance(action.choices, dict):
            return set(action.choices)
    return set()


class DocsTest(unittest.TestCase):
    def test_every_relative_link_resolves(self):
        broken = []
        for path in markdown_files():
            prose = FENCE.sub("", text(path))
            for target in LINK.findall(prose):
                if re.match(r"^[a-z]+:", target) or target.startswith("#"):
                    continue
                target = target.split("#", 1)[0]
                if not os.path.exists(os.path.join(os.path.dirname(path), target)):
                    broken.append("%s -> %s" % (os.path.relpath(path, ROOT), target))
        self.assertEqual(broken, [])

    def test_every_dash_command_named_in_a_document_exists(self):
        known = commands()
        self.assertIn("apply", known)
        unknown = []
        for path in markdown_files():
            for name in COMMAND.findall(text(path)):
                if name not in known:
                    unknown.append("%s: %s" % (os.path.relpath(path, ROOT), name))
        self.assertEqual(unknown, [])

    def test_the_car_checklist_covers_every_check_a_unit_records(self):
        checklist = text(os.path.join(ROOT, "docs", "checklist.md"))
        for key in report.CHECKS:
            self.assertIn("`%s`" % key, checklist)
        self.assertIn("not proof", checklist)


if __name__ == "__main__":
    unittest.main()

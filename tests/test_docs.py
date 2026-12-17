"""M7 and M8: the documents are true to the tool and to each other."""
import ast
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


def safety_rules():
    """Each rule in SAFETY.md: (title, pinned phrase or None, code paths, test ids)."""
    rules = []
    for section in text(os.path.join(ROOT, "SAFETY.md")).split("\n## ")[1:]:
        title = section.splitlines()[0]
        pinned = re.search(r'^\*\*Pinned in PROMPT\.md:\*\* "(.+)"$', section, re.M)
        code = re.search(r"^\*\*Code:\*\* (.+)$", section, re.M)
        tests = re.findall(r"^- `(tests/[\w./]+::\w+::\w+)`", section, re.M)
        rules.append((
            title, pinned.group(1) if pinned else None,
            re.findall(r"`([^`]+)`", code.group(1)) if code else [], tests,
        ))
    return rules


def test_exists(test_id):
    path, cls, method = test_id.split("::")
    full = os.path.join(ROOT, path)
    if not os.path.isfile(full):
        return False
    for node in ast.parse(text(full)).body:
        if isinstance(node, ast.ClassDef) and node.name == cls:
            return any(isinstance(n, ast.FunctionDef) and n.name == method for n in node.body)
    return False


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

    def test_prompt_contains_each_pinned_safety_rule(self):
        prompt = " ".join(text(os.path.join(ROOT, "PROMPT.md")).split())
        pinned = [p for _, p, _, _ in safety_rules() if p]
        self.assertGreaterEqual(len(pinned), 8)
        for phrase in pinned:
            self.assertIn(phrase, prompt)

    def test_safety_names_existing_code_and_tests_for_every_rule(self):
        rules = safety_rules()
        self.assertGreaterEqual(len(rules), 12)
        for title, _, code, tests in rules:
            with self.subTest(rule=title):
                self.assertTrue(code, "no code named")
                self.assertTrue(tests, "no test named")
                for path in code:
                    self.assertTrue(os.path.exists(os.path.join(ROOT, path)), path)
                for test_id in tests:
                    self.assertTrue(test_exists(test_id), test_id)


if __name__ == "__main__":
    unittest.main()

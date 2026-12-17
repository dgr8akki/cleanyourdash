"""Unit lists: one package per line, a comment on every line, #keep for packages left on on purpose."""
import collections
import re

from .errors import USAGE, DashError

PACKAGE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z0-9_]+)*$")
UnitList = collections.namedtuple("UnitList", "packages keep comments missing_comments")


def valid_package(name):
    return bool(PACKAGE.match(name))


def parse_text(text, source="the list"):
    packages, keep, comments, missing = [], [], {}, []
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        keeping = False
        if line.startswith("#keep "):
            keeping, line = True, line[len("#keep "):].strip()
        elif not line or line.startswith("#"):
            continue
        body, _, comment = line.partition("#")
        words = body.split()
        if len(words) != 1 or not valid_package(words[0]):
            raise DashError(
                USAGE,
                "%s, line %d: %r is not one package name. Each line holds one package and a "
                "comment, like `com.example.store  # what it is; evidence: ...`." % (source, number, raw.strip()),
            )
        name = words[0]
        comment = comment.strip()
        if comment:
            comments[name] = comment
        elif not keeping:
            missing.append(name)
        target = keep if keeping else packages
        if name not in target:
            target.append(name)
    packages = [p for p in packages if p not in keep]
    missing = [p for p in missing if p not in keep]
    return UnitList(packages, keep, comments, missing)


def load(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return parse_text(handle.read(), path)
    except OSError as problem:
        raise DashError(USAGE, "Cannot read the list %s: %s" % (path, problem.strerror or problem))

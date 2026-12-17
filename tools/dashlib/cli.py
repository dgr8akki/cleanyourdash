"""Command line parser for tools/dash.py. Each command is one block below."""
import argparse
import os
import sys

from .errors import USAGE, DashError


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        sys.stderr.write("dash.py: %s\n" % message)
        sys.exit(USAGE)


COMMANDS = [
]


def build_parser():
    parser = Parser(
        prog="dash.py",
        description="cleanyourdash: clean up an Android car head unit. "
        "Disables packages for the main user only; everything can be enabled again.",
    )
    sub = parser.add_subparsers(dest="command", metavar="command", parser_class=Parser)
    for _, add, _ in COMMANDS:
        add(sub)
    return parser


def main(argv=None, env=None):
    env = dict(os.environ) if env is None else env
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return 0
    run = {name: cmd for name, _, cmd in COMMANDS}[args.command]
    try:
        return run(args, env)
    except DashError as problem:
        sys.stderr.write(problem.message.rstrip() + "\n")
        return problem.code

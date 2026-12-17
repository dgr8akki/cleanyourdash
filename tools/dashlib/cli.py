"""Command line parser for tools/dash.py. Each command is one block below."""
import argparse
import json
import os
import sys

from . import adb, apply, backup, check, inventory, netcheck, probe, report, restore
from .errors import USAGE, DashError


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        sys.stderr.write("dash.py: %s\n" % message)
        sys.exit(USAGE)


def add_allow(p):
    p.add_argument(
        "--allow", action="append", default=[], metavar="PACKAGE",
        help="permit one protected vehicle, keyword or link package from the list; repeat per package",
    )


def add_projection(p):
    p.add_argument(
        "--no-projection", dest="projection", action="store_false",
        help="the owner does not use CarPlay or Android Auto: phone projection bridges are not protected",
    )


# probe ---------------------------------------------------------------------------

def add_probe(sub):
    p = sub.add_parser("probe", help="identify the unit (changes nothing)")
    p.add_argument("--json", action="store_true", help="print JSON")


def cmd_probe(args, env):
    info = probe.probe(adb.Adb(env=env))
    if args.json:
        print(json.dumps(info, indent=2, sort_keys=True))
    else:
        print(probe.describe(info))
    return 0


# backup --------------------------------------------------------------------------

def add_backup(sub):
    p = sub.add_parser("backup", help="save package lists, properties, settings and Home (changes nothing)")
    p.add_argument("--out", metavar="DIR", help="folder to write the backup to")


def cmd_backup(args, env):
    out = backup.backup(adb.Adb(env=env), env, args.out)
    print("Backup saved to %s" % out)
    return 0


# inventory -----------------------------------------------------------------------

def add_inventory(sub):
    p = sub.add_parser("inventory", help="classify every package (changes nothing)")
    p.add_argument("--from", dest="source", metavar="FILE", help="a saved package list, such as a backup's packages.txt")
    p.add_argument("--json", action="store_true", help="print JSON")
    add_projection(p)


def cmd_inventory(args, env):
    if args.source:
        if not os.path.isfile(args.source):
            raise DashError(USAGE, "%s is not a file." % args.source)
        snap = probe.snapshot_from_file(args.source)
    else:
        snap = probe.snapshot(adb.Adb(env=env))
    result = inventory.inventory(snap, projection=args.projection)
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        sys.stdout.write(inventory.describe(result))
    return 0


# plan ----------------------------------------------------------------------------

def add_plan(sub):
    p = sub.add_parser("plan", help="show what apply would disable and what it would refuse (changes nothing)")
    p.add_argument("list", metavar="LIST", help="the unit list, such as units/<unit>/debloat.txt")
    add_allow(p)
    add_projection(p)


def cmd_plan(args, env):
    return apply.plan(adb.Adb(env=env), env, args.list, args.allow, args.projection)


# apply ---------------------------------------------------------------------------

def add_apply(sub):
    p = sub.add_parser("apply", help="disable the next batch from a list (changes the unit)")
    p.add_argument("list", metavar="LIST", help="the unit list, such as units/<unit>/debloat.txt")
    p.add_argument("--parked", action="store_true", help="confirm the car is parked and stays parked")
    p.add_argument("--batch", type=int, default=apply.MAX_BATCH, metavar="N",
                   help="packages per batch, 1 to %d (default %d)" % (apply.MAX_BATCH, apply.MAX_BATCH))
    add_allow(p)
    add_projection(p)


def cmd_apply(args, env):
    return apply.apply(adb.Adb(env=env), env, args.list, args.parked, args.batch, args.allow, args.projection)


# check ---------------------------------------------------------------------------

def add_check(sub):
    p = sub.add_parser("check", help="compare the unit with an applied list, after a firmware update")
    p.add_argument("list", metavar="LIST", help="the unit list that was applied")
    p.add_argument("--fix", action="store_true", help="disable again what came back (changes the unit)")
    p.add_argument("--parked", action="store_true", help="confirm the car is parked; needed with --fix")
    add_allow(p)
    add_projection(p)


def cmd_check(args, env):
    return check.check(adb.Adb(env=env), env, args.list, args.fix, args.parked, args.allow, args.projection)


# restore -------------------------------------------------------------------------

def add_restore(sub):
    p = sub.add_parser("restore", help="enable again what apply disabled, from the record (changes the unit)")
    p.add_argument("--record", metavar="FILE", help="a record.json to restore from")
    which = p.add_mutually_exclusive_group()
    which.add_argument("--package", metavar="NAME", help="restore one package")
    which.add_argument("--last-batch", action="store_true", help="restore only the most recent batch")


def cmd_restore(args, env):
    return restore.restore(adb.Adb(env=env), env, args.record, args.package, args.last_batch)


# restore-script ------------------------------------------------------------------

def add_restore_script(sub):
    p = sub.add_parser("restore-script", help="write plain adb commands that undo the record (changes nothing)")
    p.add_argument("--out", metavar="FILE", help="write to this file instead of the screen")
    p.add_argument("--record", metavar="FILE", help="a record.json to read")


def cmd_restore_script(args, env):
    text = restore.script(adb.Adb(env=env), env, args.record)
    if not args.out:
        sys.stdout.write(text)
        return 0
    with open(args.out, "w", encoding="utf-8") as handle:
        handle.write(text)
    count = text.count("\n")
    print("Wrote %d restore command%s to %s" % (count, "" if count == 1 else "s", args.out))
    return 0


# closed --------------------------------------------------------------------------

def add_closed(sub):
    p = sub.add_parser("closed", help="exit 0 when the debugging port refuses connections (changes nothing)")
    p.add_argument("host", metavar="HOST", help="the unit's address, such as 192.0.2.10")
    p.add_argument("port", metavar="PORT", nargs="?", default=str(netcheck.DEFAULT_PORT), help="default 5555")


def cmd_closed(args, env):
    code, message = netcheck.closed(netcheck.check_host(args.host), netcheck.check_port(args.port))
    print(message)
    return code


# report --------------------------------------------------------------------------

def add_report(sub):
    p = sub.add_parser("report", help="write a sanitised unit.json draft and package list (changes nothing)")
    p.add_argument("--out", metavar="FILE", help="where to write the unit.json draft; packages.txt goes beside it")
    p.add_argument("--table", action="store_true", help="print the units table for units/README.md, without a unit")


def cmd_report(args, env):
    if args.table:
        sys.stdout.write(report.table())
        return 0
    return report.report(adb.Adb(env=env), env, args.out)


COMMANDS = [
    ("probe", add_probe, cmd_probe),
    ("backup", add_backup, cmd_backup),
    ("inventory", add_inventory, cmd_inventory),
    ("plan", add_plan, cmd_plan),
    ("apply", add_apply, cmd_apply),
    ("check", add_check, cmd_check),
    ("restore", add_restore, cmd_restore),
    ("restore-script", add_restore_script, cmd_restore_script),
    ("closed", add_closed, cmd_closed),
    ("report", add_report, cmd_report),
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

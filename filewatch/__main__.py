"""FileWatch CLI.

    python -m filewatch baseline <dir> [--db baseline.json] [--exclude GLOB ...]
    python -m filewatch check    <dir> [--db baseline.json] [--json changes.json] [--no-color]
    python -m filewatch update   <dir> [--db baseline.json]   # re-baseline (accept changes)
"""

import argparse
import os
import sys

from . import __version__
from .scanner import snapshot, DEFAULT_EXCLUDES
from . import baseline as bl
from .diff import compare
from .report import print_report, export_json


def cmd_baseline(args):
    excludes = DEFAULT_EXCLUDES + (args.exclude or [])
    snap = snapshot(args.directory, excludes)
    bl.save(snap, args.db, args.directory)
    print(f"FileWatch {__version__} — baseline saved: {len(snap)} files -> {args.db}")


def cmd_check(args):
    if not os.path.exists(args.db):
        sys.exit(f"error: baseline '{args.db}' not found — run 'baseline' first")
    payload = bl.load(args.db)
    excludes = DEFAULT_EXCLUDES + (args.exclude or [])
    current = snapshot(args.directory, excludes)
    changes = compare(payload["files"], current)

    print(f"\nFileWatch {__version__} — checked {len(current)} files "
          f"against baseline of {payload['file_count']} (created {payload['created']})")
    print_report(changes, os.path.abspath(args.directory),
                 color=False if args.no_color else None)
    if args.json:
        export_json(changes, os.path.abspath(args.directory), args.json)

    if any(ch["severity"] in ("critical", "high") for ch in changes):
        sys.exit(1)  # tripwire: non-zero on serious change


def cmd_update(args):
    excludes = DEFAULT_EXCLUDES + (args.exclude or [])
    snap = snapshot(args.directory, excludes)
    bl.save(snap, args.db, args.directory)
    print(f"FileWatch {__version__} — baseline updated: {len(snap)} files -> {args.db}")


def build_arg_parser():
    p = argparse.ArgumentParser(prog="filewatch",
        description="File integrity monitor — baseline a directory and detect changes.")
    p.add_argument("--version", action="version", version=f"FileWatch {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    for name, help_text in [("baseline", "create a baseline"),
                            ("check", "check current state against baseline"),
                            ("update", "re-baseline (accept current state)")]:
        sp = sub.add_parser(name, help=help_text)
        sp.add_argument("directory", help="directory to monitor")
        sp.add_argument("--db", default="baseline.json", help="baseline file (default: baseline.json)")
        sp.add_argument("--exclude", action="append", metavar="GLOB",
                        help="extra glob pattern to ignore (repeatable)")
        if name == "check":
            sp.add_argument("--json", metavar="PATH", help="export changes to JSON")
            sp.add_argument("--no-color", action="store_true", help="disable colored output")

    return p


def main(argv=None):
    args = build_arg_parser().parse_args(argv)
    {"baseline": cmd_baseline, "check": cmd_check, "update": cmd_update}[args.command](args)


if __name__ == "__main__":
    main()

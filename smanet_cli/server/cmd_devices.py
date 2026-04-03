"""
smanet server devices — list connected devices (from server state file or placeholder).
"""
import sys


def add_parser(subparsers):
    p = subparsers.add_parser("devices", help="List connected devices (see server log when running start)")
    p.set_defaults(func=run)


def run(args) -> int:
    print("Connected devices are shown in the server log when you run 'smanet server start'.", file=sys.stderr)
    return 0

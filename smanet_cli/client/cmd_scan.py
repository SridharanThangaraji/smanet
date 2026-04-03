"""
smanet client scan — discover S-MANET nodes on local network (uses discovery module).
"""
import sys


def add_parser(subparsers):
    p = subparsers.add_parser("scan", help="Discover S-MANET servers on local network")
    p.add_argument("--timeout", "-t", type=float, default=2.0, help="Probe timeout seconds")
    p.set_defaults(func=run)


def run(args) -> int:
    try:
        from smanet.discovery.broadcast import discover_nodes
    except ImportError:
        print("Discovery not available (smanet.discovery not found).", file=sys.stderr)
        return 0
    nodes = discover_nodes(timeout=getattr(args, "timeout", 2.0))
    if not nodes:
        print("No S-MANET nodes found.")
        return 0
    for n in nodes:
        print(n.name or "(unnamed)", n.address, n.port)
    return 0

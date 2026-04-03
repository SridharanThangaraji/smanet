#!/usr/bin/env python3
"""
Single CLI entry:

- Advanced: ``smanet client ...`` / ``smanet server ...``
- Simple:   ``smanet --client`` / ``smanet --server``
"""
import argparse
import sys
from pathlib import Path
from types import SimpleNamespace


def run_simple_server(argv: list[str]) -> int:
    """
    Simplified server: ``smanet --server [--port N] [--udp]``.

    - Creates a default config and share directory under ``~/.smanet`` if missing
    - Starts the normal ``server start`` command with that config
    """
    import json

    # Strip the flag itself before parsing additional options
    filtered = [a for a in argv if a != "--server"]
    p = argparse.ArgumentParser(prog="smanet --server", description="Simple S-MANET server")
    p.add_argument("--port", "-p", type=int, default=9001, help="Listen port (default 9001)")
    p.add_argument("--host", default="0.0.0.0", help="Bind host (default 0.0.0.0)")
    p.add_argument("--udp", action="store_true", help="Use UDP instead of TCP")
    p.add_argument(
        "--username",
        "-u",
        default="server",
        help="Server username advertised to clients (default: server)",
    )
    p.add_argument(
        "--discovery",
        action="store_true",
        help="Enable discovery replies (default off in simple mode)",
    )
    p.add_argument(
        "--adhoc",
        action="store_true",
        help="Create Wi-Fi ad-hoc (IBSS) network before starting server (Linux only)",
    )
    p.add_argument(
        "--adhoc-ssid",
        default="SMANET_ADHOC",
        help="SSID to use for ad-hoc mode (default: SMANET_ADHOC)",
    )
    p.add_argument(
        "--adhoc-channel",
        type=int,
        default=6,
        help="Wi-Fi channel for ad-hoc mode (default: 6)",
    )
    p.add_argument(
        "--adhoc-iface",
        help="Wi-Fi interface to use for ad-hoc mode (e.g. wlan0)",
    )
    p.add_argument(
        "--adhoc-ip",
        default="10.10.0.1/24",
        help="IPv4 address/CIDR to assign in ad-hoc mode (default: 10.10.0.1/24)",
    )
    args = p.parse_args(filtered)

    # Ensure ~/.smanet layout exists
    base = Path.home() / ".smanet"
    share_root = base / "share"
    public_dir = share_root / "public"
    base.mkdir(parents=True, exist_ok=True)
    public_dir.mkdir(parents=True, exist_ok=True)

    # Seed a small README the first time to confirm it's working
    readme = public_dir / "README.txt"
    if not readme.exists():
        readme.write_text(
            "This directory is shared via S-MANET.\n"
            "You can list it with: smanet --client list /public\n"
        )

    # Create a minimal JSON policy if missing
    config_path = base / "config.json"
    if not config_path.exists():
        policy = {
            "share_root": str(share_root),
            "rules": [
                {
                    "username": "client",
                    "path_prefix": "/",
                    "allow_read": True,
                    "allow_list": True,
                }
            ],
        }
        config_path.write_text(json.dumps(policy, indent=2))

    from smanet_cli.server.cmd_start import run as server_run

    # Optional ad-hoc setup
    adhoc_ctx = None
    host = args.host
    if getattr(args, "adhoc", False):
        try:
            from smanet_cli.adhoc import create_adhoc_network

            adhoc_ctx = create_adhoc_network(
                ssid=args.adhoc_ssid,
                channel=args.adhoc_channel,
                ip_cidr=args.adhoc_ip,
                iface=args.adhoc_iface,
            )
            # Bind server to its ad-hoc IP
            host = args.adhoc_ip.split("/", 1)[0]
        except Exception as exc:  # pragma: no cover - defensive
            print(f"[adhoc] failed to set up ad-hoc network: {exc}", file=sys.stderr)
            return 1

    ns = SimpleNamespace(
        config=str(config_path),
        host=host,
        port=args.port,
        udp=args.udp,
        username=args.username,
        discovery=args.discovery,
    )
    try:
        return server_run(ns)
    finally:
        if adhoc_ctx is not None:
            try:
                from smanet_cli.adhoc import teardown_adhoc

                teardown_adhoc(adhoc_ctx)
            except Exception as exc:  # pragma: no cover - defensive
                print(f"[adhoc] warning: teardown failed: {exc}", file=sys.stderr)


def run_simple_client(argv: list[str]) -> int:
    """
    Simplified client: ``smanet --client [--host H] [--port N]``.

    - If no host is given, tries discovery and falls back to prompting
    - Always runs in interactive mode (get/list shell)
    """
    # Strip the flag itself before parsing additional options
    filtered = [a for a in argv if a != "--client"]
    p = argparse.ArgumentParser(prog="smanet --client", description="Simple S-MANET client")
    p.add_argument("--host", help="Server host (default: discover or prompt)")
    p.add_argument("--port", "-p", type=int, default=9001, help="Server port (default 9001)")
    p.add_argument("--udp", action="store_true", help="Use UDP instead of TCP")
    p.add_argument(
        "--username",
        "-u",
        default="client",
        help="Client username (default: client)",
    )
    p.add_argument(
        "--timeout",
        "-t",
        type=float,
        default=2.0,
        help="Discovery timeout seconds (when host is not provided)",
    )
    p.add_argument(
        "--adhoc",
        action="store_true",
        help="Join Wi-Fi ad-hoc (IBSS) network before connecting (Linux only)",
    )
    p.add_argument(
        "--adhoc-ssid",
        default="SMANET_ADHOC",
        help="SSID to use for ad-hoc mode (default: SMANET_ADHOC)",
    )
    p.add_argument(
        "--adhoc-channel",
        type=int,
        default=6,
        help="Wi-Fi channel for ad-hoc mode (default: 6)",
    )
    p.add_argument(
        "--adhoc-iface",
        help="Wi-Fi interface to use for ad-hoc mode (e.g. wlan0)",
    )
    p.add_argument(
        "--adhoc-ip",
        help="Optional IPv4 address/CIDR to assign locally in ad-hoc mode (e.g. 10.10.0.10/24)",
    )
    p.add_argument(
        "--wifi-ssid",
        help="If set, first try to connect Wi-Fi to this SSID (nmcli required)",
    )
    p.add_argument(
        "--wifi-iface",
        help="Optional Wi-Fi interface name for nmcli (e.g. wlan0)",
    )
    p.add_argument(
        "--wifi-password",
        help="Optional Wi-Fi password (WPA-PSK) for nmcli",
    )
    args = p.parse_args(filtered)

    # Optional: hop to the requested Wi-Fi network in non-ad-hoc mode
    if args.wifi_ssid and not getattr(args, "adhoc", False):
        try:
            from smanet_cli.wifi import ensure_connected

            ensure_connected(args.wifi_ssid, args.wifi_iface, args.wifi_password)
        except Exception as exc:  # pragma: no cover - defensive
            print(f"[wifi] warning: auto-connect failed unexpectedly: {exc!r}", file=sys.stderr)

    # Optional: join ad-hoc network before discovery/connecting
    adhoc_ctx = None
    if getattr(args, "adhoc", False):
        try:
            from smanet_cli.adhoc import join_adhoc_network

            adhoc_ctx = join_adhoc_network(
                ssid=args.adhoc_ssid,
                channel=args.adhoc_channel,
                ip_cidr=args.adhoc_ip,
                iface=args.adhoc_iface,
            )
        except Exception as exc:  # pragma: no cover - defensive
            print(f"[adhoc] failed to join ad-hoc network: {exc}", file=sys.stderr)
            return 1

    host = args.host
    port = args.port

    # In ad-hoc mode, default to well-known server IP unless user overrides
    if getattr(args, "adhoc", False) and host is None:
        host = "10.10.0.1"

    # Try automatic discovery if host is not provided and we are not in strict ad-hoc mode
    if host is None:
        try:
            from smanet.discovery.broadcast import discover_nodes

            nodes = discover_nodes(timeout=args.timeout)
        except ImportError:
            nodes = []

        if nodes:
            node = nodes[0]
            host = node.address
            port = node.port
            name = node.name or host
            print(f"[client] discovered {name} at {host}:{port}")
        else:
            # Fall back to prompting the user
            host = input("Server host (e.g. 192.168.1.10): ").strip()
            if not host:
                print("No host provided, exiting.", file=sys.stderr)
                return 1

    from smanet_cli.client.cmd_connect import run as connect_run

    ns = SimpleNamespace(
        host=host,
        port=port,
        udp=args.udp,
        username=args.username,
        interactive=True,
    )
    try:
        return connect_run(ns)
    finally:
        if adhoc_ctx is not None:
            try:
                from smanet_cli.adhoc import teardown_adhoc

                teardown_adhoc(adhoc_ctx)
            except Exception as exc:  # pragma: no cover - defensive
                print(f"[adhoc] warning: teardown failed: {exc}", file=sys.stderr)


def main() -> int:
    # Fast path: simple mode flags
    argv = sys.argv[1:]
    if "--server" in argv:
        return run_simple_server(argv)
    if "--client" in argv:
        return run_simple_client(argv)

    # Full CLI with subcommands
    ap = argparse.ArgumentParser(prog="smanet", description="S-MANET: secure overlay for MANET")
    sub = ap.add_subparsers(dest="mode", required=True, help="client or server")

    # smanet client ...
    client_p = sub.add_parser("client", help="Client mode: scan, connect, get, list")
    client_sub = client_p.add_subparsers(dest="command", required=True)
    from smanet_cli.client.cmd_scan import add_parser as add_scan
    from smanet_cli.client.cmd_connect import add_parser as add_connect
    from smanet_cli.client.cmd_get import add_parser as add_get
    from smanet_cli.client.cmd_list import add_parser as add_list
    add_scan(client_sub)
    add_connect(client_sub)
    add_get(client_sub)
    add_list(client_sub)

    # smanet server ...
    server_p = sub.add_parser("server", help="Server mode: start, devices")
    server_sub = server_p.add_subparsers(dest="command", required=True)
    from smanet_cli.server.cmd_start import add_parser as add_start
    from smanet_cli.server.cmd_devices import add_parser as add_devices
    add_start(server_sub)
    add_devices(server_sub)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())

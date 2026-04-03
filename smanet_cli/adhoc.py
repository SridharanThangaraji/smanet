"""
Linux Wi-Fi ad-hoc (IBSS) helper for S-MANET.

This module does not try to hide that ad-hoc setup is platform-specific
and fragile. It provides a *best-effort* wrapper around common Linux
tools (``iw``, ``ip``, optionally ``nmcli``) so that the simple
``smanet --server --adhoc`` / ``smanet --client --adhoc`` modes can
bring an interface into an IBSS cell and assign an IP address.
"""
from __future__ import annotations

from dataclasses import dataclass
import ipaddress
import shutil
import subprocess
import sys
from typing import Optional


class AdhocError(RuntimeError):
    """Raised when ad-hoc setup fails in a way we should surface."""


@dataclass
class AdhocContext:
    iface: str
    ssid: str
    channel: int
    ip_cidr: str


def _run(cmd: list[str]) -> None:
    """Run a command, raising AdhocError on failure."""
    try:
        result = subprocess.run(cmd, check=False, capture_output=True, text=True)
    except Exception as exc:  # pragma: no cover - very unlikely
        raise AdhocError(f"failed to run {cmd!r}: {exc!r}") from exc
    if result.returncode != 0:
        out = (result.stderr or result.stdout or "").strip()
        raise AdhocError(f"{cmd!r} exited with {result.returncode}: {out}")


def _channel_to_freq(channel: int) -> int:
    """Very small mapping for 2.4 GHz channels 1–13."""
    if not (1 <= channel <= 13):
        raise AdhocError(f"unsupported Wi-Fi channel {channel!r} (expected 1–13)")
    return 2412 + (channel - 1) * 5


def detect_wifi_iface() -> Optional[str]:
    """
    Try to detect a Wi-Fi interface name (e.g. wlan0) on Linux.

    First uses ``iw dev``, then falls back to ``nmcli device``.
    Returns None if nothing obvious is found.
    """
    iw = shutil.which("iw")
    if iw is not None:
        try:
            result = subprocess.run(
                [iw, "dev"],
                check=False,
                capture_output=True,
                text=True,
            )
            if result.returncode == 0:
                for line in result.stdout.splitlines():
                    line = line.strip()
                    if line.startswith("Interface "):
                        return line.split()[1]
        except Exception:
            pass

    nmcli = shutil.which("nmcli")
    if nmcli is not None:
        try:
            result = subprocess.run(
                [nmcli, "-t", "-f", "DEVICE,TYPE", "device"],
                check=False,
                capture_output=True,
                text=True,
            )
            if result.returncode == 0:
                for line in result.stdout.splitlines():
                    parts = line.strip().split(":")
                    if len(parts) == 2 and parts[1] == "wifi" and parts[0]:
                        return parts[0]
        except Exception:
            pass

    return None


def _parse_ip_cidr(ip_cidr: str) -> ipaddress.IPv4Interface:
    try:
        return ipaddress.IPv4Interface(ip_cidr)
    except Exception as exc:
        raise AdhocError(f"invalid IP/CIDR {ip_cidr!r}: {exc}") from exc


def create_adhoc_network(
    ssid: str,
    channel: int,
    ip_cidr: str,
    iface: Optional[str] = None,
    password: Optional[str] = None,  # unused for IBSS, kept for future
) -> AdhocContext:
    """
    Create an ad-hoc (IBSS) network on the given interface.

    - Sets interface type to ibss
    - Brings interface up
    - Joins the SSID/channel
    - Assigns the given IP/CIDR to the interface
    """
    if not ssid:
        raise AdhocError("SSID must not be empty")

    ip_if = _parse_ip_cidr(ip_cidr)
    if iface is None:
        iface = detect_wifi_iface()
    if not iface:
        raise AdhocError("could not detect Wi-Fi interface; please pass --adhoc-iface")

    if shutil.which("iw") is None or shutil.which("ip") is None:
        raise AdhocError("iw and ip commands are required for ad-hoc mode on Linux")

    freq = _channel_to_freq(channel)

    print(
        f"[adhoc] creating IBSS SSID '{ssid}' on {iface}, channel {channel}, IP {ip_cidr}",
        file=sys.stderr,
    )

    # Ensure interface is up and in ibss mode, then join the cell.
    _run(["ip", "link", "set", iface, "down"])
    _run(["iw", "dev", iface, "set", "type", "ibss"])
    _run(["ip", "link", "set", iface, "up"])
    _run(["iw", "dev", iface, "ibss", "join", ssid, str(freq)])

    # Flush any previous address and assign our IP
    _run(["ip", "addr", "flush", "dev", iface])
    _run(["ip", "addr", "add", str(ip_if), "dev", iface])

    return AdhocContext(iface=iface, ssid=ssid, channel=channel, ip_cidr=ip_cidr)


def join_adhoc_network(
    ssid: str,
    channel: int,
    ip_cidr: Optional[str] = None,
    iface: Optional[str] = None,
    password: Optional[str] = None,  # unused for IBSS, kept for symmetry
) -> AdhocContext:
    """
    Join an existing ad-hoc (IBSS) network.

    If ``ip_cidr`` is not provided, this function will *not* assign an IP
    and expects the user or surrounding tooling (e.g. DHCP, static config)
    to handle addressing. In simple S-MANET mode we typically pass an IP.
    """
    if not ssid:
        raise AdhocError("SSID must not be empty")

    ip_if = _parse_ip_cidr(ip_cidr) if ip_cidr else None
    if iface is None:
        iface = detect_wifi_iface()
    if not iface:
        raise AdhocError("could not detect Wi-Fi interface; please pass --adhoc-iface")

    if shutil.which("iw") is None or shutil.which("ip") is None:
        raise AdhocError("iw and ip commands are required for ad-hoc mode on Linux")

    freq = _channel_to_freq(channel)

    print(
        f"[adhoc] joining IBSS SSID '{ssid}' on {iface}, channel {channel}"
        + (f", IP {ip_cidr}" if ip_if else ""),
        file=sys.stderr,
    )

    _run(["ip", "link", "set", iface, "down"])
    _run(["iw", "dev", iface, "set", "type", "ibss"])
    _run(["ip", "link", "set", iface, "up"])
    _run(["iw", "dev", iface, "ibss", "join", ssid, str(freq)])

    if ip_if is not None:
        _run(["ip", "addr", "flush", "dev", iface])
        _run(["ip", "addr", "add", str(ip_if), "dev", iface])

    return AdhocContext(iface=iface, ssid=ssid, channel=channel, ip_cidr=ip_cidr or "")


def teardown_adhoc(ctx: AdhocContext) -> None:
    """
    Best-effort cleanup for an ad-hoc interface.

    - Leaves the IBSS cell
    - Flushes IPs from the interface
    - Leaves the interface up so a network manager can take over again
    """
    iface = ctx.iface
    print(f"[adhoc] tearing down IBSS on {iface}", file=sys.stderr)

    if shutil.which("iw") is not None:
        try:
            _run(["iw", "dev", iface, "ibss", "leave"])
        except AdhocError as exc:
            print(f"[adhoc] warning: ibss leave failed: {exc}", file=sys.stderr)

    if shutil.which("ip") is not None:
        try:
            _run(["ip", "addr", "flush", "dev", iface])
        except AdhocError as exc:
            print(f"[adhoc] warning: addr flush failed: {exc}", file=sys.stderr)


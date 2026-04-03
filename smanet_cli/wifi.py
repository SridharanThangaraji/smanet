"""
Best-effort Wi-Fi helper for simple S-MANET modes.

This module does **not** manage all network setups; it just tries to
connect to a given SSID using NetworkManager's ``nmcli`` if available.
If that fails or ``nmcli`` is missing, it prints a hint and returns.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from typing import Optional


def ensure_connected(
    ssid: str,
    iface: Optional[str] = None,
    password: Optional[str] = None,
) -> None:
    """
    Try to connect the given Wi-Fi interface (or default) to ``ssid``.

    - Uses ``nmcli device wifi connect`` if ``nmcli`` is present.
    - Prints warnings to stderr on failure but does not raise.
    """
    if not ssid:
        return

    if shutil.which("nmcli") is None:
        print(
            f"[wifi] nmcli not found; please connect to SSID '{ssid}' manually.",
            file=sys.stderr,
        )
        return

    cmd = ["nmcli", "device", "wifi", "connect", ssid]
    if iface:
        cmd += ["ifname", iface]
    if password:
        cmd += ["password", password]

    print(f"[wifi] attempting to connect to SSID '{ssid}' via nmcli...", file=sys.stderr)
    try:
        result = subprocess.run(cmd, check=False, capture_output=True, text=True)
    except Exception as exc:  # pragma: no cover - very unlikely in normal env
        print(f"[wifi] error running nmcli: {exc!r}", file=sys.stderr)
        return

    if result.returncode != 0:
        print(
            f"[wifi] nmcli failed (exit {result.returncode}). "
            f"Output: {result.stderr.strip() or result.stdout.strip()}",
            file=sys.stderr,
        )
        print(
            f"[wifi] please ensure you can join '{ssid}' manually, then re-run smanet.",
            file=sys.stderr,
        )
        return

    print(f"[wifi] connected to '{ssid}' (NetworkManager).", file=sys.stderr)


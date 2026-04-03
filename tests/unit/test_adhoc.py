"""
Unit-style tests for smanet_cli.adhoc and simple --adhoc flags.

These tests mock subprocess and shutil so no real Wi-Fi changes occur.
"""
from __future__ import annotations

from types import SimpleNamespace
from unittest import mock

import smanet_cli.adhoc as adhoc
from smanet_cli.main import run_simple_client, run_simple_server


def _fake_run_success(cmd, check=False, capture_output=True, text=True):
    class Result:
        def __init__(self):
            self.returncode = 0
            self.stdout = ""
            self.stderr = ""

    return Result()


@mock.patch("shutil.which", return_value="/usr/bin/iw")
@mock.patch("subprocess.run")
def test_detect_wifi_iface_uses_iw(run, which):
    # Simulate iw dev output with one interface
    run.return_value = SimpleNamespace(returncode=0, stdout="Interface wlan0\n", stderr="")
    iface = adhoc.detect_wifi_iface()
    assert iface == "wlan0"


@mock.patch("shutil.which")
@mock.patch("subprocess.run")
def test_create_adhoc_network_happy_path(run, which):
    # Pretend iw and ip are available
    def which_side_effect(name):
        if name in ("iw", "ip"):
            return f"/usr/bin/{name}"
        return None

    which.side_effect = which_side_effect
    run.side_effect = _fake_run_success

    ctx = adhoc.create_adhoc_network(
        ssid="TEST_ADHOC",
        channel=6,
        ip_cidr="10.10.0.1/24",
        iface="wlan0",
    )
    assert ctx.iface == "wlan0"
    assert ctx.ssid == "TEST_ADHOC"
    assert ctx.ip_cidr == "10.10.0.1/24"


@mock.patch("shutil.which")
@mock.patch("subprocess.run")
def test_join_adhoc_network_assigns_ip_when_given(run, which):
    def which_side_effect(name):
        if name in ("iw", "ip"):
            return f"/usr/bin/{name}"
        return None

    which.side_effect = which_side_effect
    run.side_effect = _fake_run_success

    ctx = adhoc.join_adhoc_network(
        ssid="TEST_ADHOC",
        channel=6,
        ip_cidr="10.10.0.10/24",
        iface="wlan0",
    )
    assert ctx.iface == "wlan0"
    assert ctx.ip_cidr == "10.10.0.10/24"


@mock.patch("smanet_cli.adhoc.create_adhoc_network")
@mock.patch("smanet_cli.server.cmd_start.run", return_value=0)
def test_run_simple_server_with_adhoc_uses_adhoc_ip(server_run, create_adhoc):
    # Fake context and ensure server gets called with host from --adhoc-ip
    create_adhoc.return_value = adhoc.AdhocContext(
        iface="wlan0", ssid="TEST", channel=6, ip_cidr="10.10.0.1/24"
    )

    argv = ["--server", "--adhoc", "--adhoc-ssid", "TEST", "--adhoc-ip", "10.10.0.1/24"]
    rc = run_simple_server(argv)
    assert rc == 0
    assert server_run.call_count == 1
    ns = server_run.call_args.args[0]
    assert ns.host == "10.10.0.1"


@mock.patch("smanet_cli.adhoc.join_adhoc_network")
@mock.patch("smanet_cli.client.cmd_connect.run", return_value=0)
def test_run_simple_client_with_adhoc_defaults_host(connect_run, join_adhoc):
    join_adhoc.return_value = adhoc.AdhocContext(
        iface="wlan0", ssid="TEST", channel=6, ip_cidr="10.10.0.10/24"
    )

    argv = ["--client", "--adhoc", "--adhoc-ssid", "TEST", "--adhoc-ip", "10.10.0.10/24"]
    rc = run_simple_client(argv)
    assert rc == 0
    assert connect_run.call_count == 1
    ns = connect_run.call_args.args[0]
    assert ns.host == "10.10.0.1"

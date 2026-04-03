"""Unit tests for CLI entry point and help — 8 tests (total 51)."""
import sys
from pathlib import Path
from unittest.mock import patch

# smanet_cli is at project root; append root so we can import smanet_cli (src still first for smanet package)
root = Path(__file__).resolve().parent.parent.parent
if str(root) not in sys.path:
    sys.path.append(str(root))

from smanet_cli.main import main as cli_main


def test_main_help_exits_zero():
    with patch("sys.argv", ["smanet", "--help"]):
        try:
            exit_code = cli_main()
        except SystemExit as e:
            exit_code = e.code if e.code is not None else 0
    assert exit_code == 0


def test_main_help_short():
    with patch("sys.argv", ["smanet", "-h"]):
        try:
            exit_code = cli_main()
        except SystemExit as e:
            exit_code = e.code if e.code is not None else 0
    assert exit_code == 0


def test_main_client_help():
    with patch("sys.argv", ["smanet", "client", "--help"]):
        try:
            exit_code = cli_main()
        except SystemExit as e:
            exit_code = e.code if e.code is not None else 0
    assert exit_code == 0


def test_main_server_help():
    with patch("sys.argv", ["smanet", "server", "--help"]):
        try:
            exit_code = cli_main()
        except SystemExit as e:
            exit_code = e.code if e.code is not None else 0
    assert exit_code == 0


def test_main_unknown_subcommand():
    with patch("sys.argv", ["smanet", "unknown"]):
        try:
            exit_code = cli_main()
        except SystemExit as e:
            exit_code = e.code if e.code is not None else 1
    assert exit_code != 0


def test_main_client_scan_help():
    with patch("sys.argv", ["smanet", "client", "scan", "--help"]):
        try:
            exit_code = cli_main()
        except SystemExit as e:
            exit_code = e.code if e.code is not None else 0
    assert exit_code == 0


def test_main_server_start_help():
    with patch("sys.argv", ["smanet", "server", "start", "--help"]):
        try:
            exit_code = cli_main()
        except SystemExit as e:
            exit_code = e.code if e.code is not None else 0
    assert exit_code == 0


def test_main_no_args_shows_help():
    with patch("sys.argv", ["smanet"]):
        try:
            exit_code = cli_main()
        except SystemExit as e:
            exit_code = e.code if e.code is not None else 0
    assert exit_code in (0, 1, 2)

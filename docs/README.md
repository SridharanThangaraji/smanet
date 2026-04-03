# S-MANET

S-MANET is a secure overlay protocol for mobile ad hoc networks (MANETs). It provides authenticated, integrity-protected communication and file transfer between nodes over TCP or UDP.

## Overview

- **Identity**: Ed25519 keys; node identity is independent of IP/MAC.
- **Security**: Signed HELLO, X25519 key agreement, ChaCha20-Poly1305 for session traffic.
- **File transfer**: Request/response protocol for get-file and list-dir with access policy.
- **Discovery**: Optional UDP broadcast to find S-MANET servers on the local subnet.

Specifications are in [spec/](spec/): protocol, packet format, state machine, file transfer.

## Project structure

| Path | Description |
|------|-------------|
| `src/smanet/` | Core library (crypto, transport, file transfer) |
| `smanet_cli/` | CLI entry point and subcommands (client, server) |
| `config/`, `configs/` | Policy and config (e.g. `config/example.yaml`) |
| `scripts/`, `tools/` | Helper scripts and tooling |
| `tests/` | Unit and integration tests |
| `docs/` | Documentation (you are here) |
| `docker/` | Dockerfile and run instructions |

## Build and run

### Manual use (no install)

From the project root you can run the CLI with a single script, no `pip install` needed:

```bash
python smanet.py --help
python smanet.py client scan
python smanet.py client get / --host 127.0.0.1 --output out.bin
python smanet.py client list /
python smanet.py client connect HOST [PORT] [--interactive]
python smanet.py server start [--config config/example.yaml] [--port 9001]
python smanet.py server devices
```

Or make the script executable and run it directly:

```bash
chmod +x smanet.py
./smanet.py client scan
```

### Install (editable)

From the project root:

```bash
pip install -e .
```

Then the `smanet` command is available on your PATH:

```bash
smanet client scan
smanet server start --config config/example.yaml
```

Optional YAML config support:

```bash
pip install -e ".[yaml]"
```

### Single CLI

One entry point: `smanet` (or `python smanet.py`) with two modes.

- **Client**: `smanet client scan | connect | get | list`
- **Server**: `smanet server start | devices`

Examples:

```bash
# Discover nodes on local network
smanet client scan

# Connect to server (with optional interactive shell)
smanet client connect 192.168.1.10 9001 --interactive

# One-shot get/list
smanet client get /public/readme.txt --output readme.txt --host 192.168.1.10
smanet client list /

# Start server (policy from config)
smanet server start --config config/example.yaml --port 9001

# Optional: respond to discovery probes
smanet server start --config config/example.yaml --discovery
```

### Config

Copy `config/example.yaml` to `config/config.yaml`, set `share_root` and `rules` (username/node_id, path_prefix, allow_read, allow_list). See `config/example.yaml` for format.

### Run tests

From project root, with the package on PYTHONPATH:

```bash
PYTHONPATH=src pytest tests/ -v
```

Or after `pip install -e .`:

```bash
pytest tests/ -v
```

## Ad-hoc Wi‑Fi mode (Linux)

On Linux, S-MANET can run over a Wi‑Fi ad-hoc (IBSS) link instead of a
normal infrastructure Wi‑Fi or wired network. The CLI includes
\"simple\" modes that manage the ad-hoc network for you using system
tools like `iw` and `ip`.

Requirements:

- Linux with `iw` and `ip` available on `PATH`.
- Root/sudo privileges to change Wi‑Fi mode and assign IP addresses.
- A Wi‑Fi interface that supports ad-hoc/IBSS mode.

### Start ad-hoc server

On the first laptop (the file-sharing node):

```bash
sudo smanet --server --adhoc --adhoc-ssid SMANET_ADHOC \
    --adhoc-ip 10.10.0.1/24 --discovery
```

This will:

- Create `~/.smanet/share/public` and a minimal policy.
- Switch a Wi‑Fi interface into ad-hoc (IBSS) mode with SSID
  `SMANET_ADHOC` on channel 6.
- Assign `10.10.0.1/24` to that interface.
- Start the S-MANET server bound to `10.10.0.1:9001` and enable
  discovery replies.

### Join from ad-hoc client

On the second laptop:

```bash
sudo smanet --client --adhoc --adhoc-ssid SMANET_ADHOC \
    --adhoc-ip 10.10.0.10/24
```

This will:

- Switch a Wi‑Fi interface into ad-hoc mode and join `SMANET_ADHOC` on
  channel 6.
- Assign `10.10.0.10/24` to that interface.
- Connect to `10.10.0.1:9001` (the default ad-hoc server IP).
- Drop into the interactive shell where you can run:

```text
list /public
get /public/README.txt --output README.txt
exit
```

No external AP/hotspot is required; both laptops form a direct
ad-hoc link at the Wi‑Fi layer and S-MANET runs on top of that IP
connectivity.

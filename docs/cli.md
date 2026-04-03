# S-MANET CLI reference

Single entry point: **smanet** with two top-level modes, **client** and **server**.

---

## smanet client

Client mode: discover servers, connect, and perform file operations.

### smanet client scan

Discover S-MANET servers on the local network (UDP broadcast).

```text
smanet client scan [--timeout SECONDS]
```

- **--timeout, -t**: Probe timeout in seconds (default: 2.0).
- Output: one line per discovered node (name, address, port).

### smanet client connect \<host> [port]

Connect to a server. Optionally start an interactive shell.

```text
smanet client connect HOST [PORT] [--udp] [--username NAME] [--interactive]
```

- **HOST**: Server hostname or IP.
- **PORT**: Server port (default: 9001).
- **--udp**: Use UDP instead of TCP.
- **--username, -u**: Client username (default: client).
- **--interactive, -i**: After connect, prompt for commands: `get <path> [--output FILE]`, `list <path>`, `exit`.

### smanet client get \<path>

Download a file from the server.

```text
smanet client get PATH [--output FILE] [--host HOST] [--port PORT] [--udp] [--username NAME]
```

- **PATH**: Remote path (e.g. `/` or `/public/file.txt`).
- **--output, -o**: Write to file; default is stdout.
- **--host, -H**: Server host (default: 127.0.0.1).
- **--port, -p**: Server port (default: 9001).
- **--udp**: Use UDP.
- **--username, -u**: Client username.

### smanet client list \<path>

List a directory on the server.

```text
smanet client list PATH [--host HOST] [--port PORT] [--udp] [--username NAME]
```

- **PATH**: Remote path (e.g. `/` or `/public`).
- **--host, -H**, **--port, -p**, **--udp**, **--username, -u**: Same as for **get**.

Output: one line per entry, `d NAME` for directories and `f NAME` for files.

---

## smanet server

Server mode: run the S-MANET file server and list devices.

### smanet server start

Start the server: load policy, bind TCP or UDP, accept connections.

```text
smanet server start [--config PATH] [--host HOST] [--port PORT] [--udp] [--username NAME] [--discovery]
```

- **--config, -c**: Policy config file (YAML or JSON). Default: config/config.yaml.
- **--host**: Bind address (default: 0.0.0.0).
- **--port, -p**: Listen port (default: 9001).
- **--udp**: Use UDP instead of TCP.
- **--username, -u**: Server username (default: server).
- **--discovery**: Enable UDP discovery responder; replies to **smanet client scan** with this server’s name and port.

### smanet server devices

List connected devices. In the current version, connected devices are shown in the server log when clients connect; this subcommand reports that.

```text
smanet server devices
```

---

## Simple modes: smanet --client / smanet --server

For quick setup, especially in ad-hoc scenarios, the project provides
\"simple\" modes that wrap the full CLI:

- `smanet --server [...]`
- `smanet --client [...]`

### smanet --server (simple server)

```text
smanet --server [--port PORT] [--host HOST] [--udp]
                [--username NAME] [--discovery]
                [--adhoc] [--adhoc-ssid SSID]
                [--adhoc-channel N] [--adhoc-iface IFACE]
                [--adhoc-ip CIDR]
```

- **--adhoc**: Create a Linux Wi‑Fi ad-hoc (IBSS) network on the chosen
  interface before starting the S-MANET server.
- **--adhoc-ssid**: SSID for the ad-hoc cell (default: `SMANET_ADHOC`).
- **--adhoc-channel**: 2.4 GHz channel (1–13) for ad-hoc mode
  (default: `6`).
- **--adhoc-iface**: Wi‑Fi interface name (e.g. `wlan0`). If omitted,
  S-MANET tries to auto-detect a wireless interface using `iw` or
  `nmcli`.
- **--adhoc-ip**: IPv4 address with CIDR to assign to the ad-hoc
  interface (default: `10.10.0.1/24`). The server will bind to this IP.

In simple mode, `~/.smanet/share/public` is created automatically and
exposed via a minimal policy stored at `~/.smanet/config.json`.

### smanet --client (simple client)

```text
smanet --client [--host HOST] [--port PORT] [--udp]
                [--username NAME] [--timeout SECONDS]
                [--adhoc] [--adhoc-ssid SSID]
                [--adhoc-channel N] [--adhoc-iface IFACE]
                [--adhoc-ip CIDR]
                [--wifi-ssid SSID] [--wifi-iface IFACE]
                [--wifi-password PASS]
```

- **--adhoc**: Join a Linux Wi‑Fi ad-hoc (IBSS) network before
  connecting to a S-MANET server.
- **--adhoc-ssid**, **--adhoc-channel**, **--adhoc-iface**,
  **--adhoc-ip**: Same meaning as for the server. If `--adhoc-ip` is
  provided, that IP/CIDR is assigned locally before connecting.
- In ad-hoc mode, if `--host` is not provided, the client defaults to
  `10.10.0.1` (the default server ad-hoc IP).
- **--wifi-ssid / --wifi-iface / --wifi-password**: Optional helper for
  non-ad-hoc setups; S-MANET will attempt to connect to the given SSID
  using `nmcli` before discovery/connection. These are ignored when
  `--adhoc` is given.

On success, `smanet --client` always starts the interactive `get/list`
shell as described in the main README.

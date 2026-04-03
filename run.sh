#!/usr/bin/env bash
#
# Convenience wrapper to run S-MANET from the project root.
#
# Examples:
#   ./run.sh server           # simple server (normal network)
#   ./run.sh client           # simple client (normal network)
#   ./run.sh server-adhoc     # ad-hoc Wi‑Fi server (Linux, sudo recommended)
#   ./run.sh client-adhoc     # ad-hoc Wi‑Fi client (Linux, sudo recommended)
#
# Any extra arguments after the subcommand are passed through to S-MANET.

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

# Prefer installed 'smanet' if available, otherwise fall back to python smanet.py
if command -v smanet >/dev/null 2>&1; then
  SMANET_CMD=(smanet)
else
  SMANET_CMD=(python smanet.py)
fi

mode="${1:-}"
shift || true

case "$mode" in
  server)
    # Simple server on normal network
    exec "${SMANET_CMD[@]}" --server "$@"
    ;;

  client)
    # Simple client on normal network
    exec "${SMANET_CMD[@]}" --client "$@"
    ;;

  server-adhoc)
    # Ad-hoc Wi‑Fi server with sensible defaults
    exec "${SMANET_CMD[@]}" --server --adhoc --adhoc-ssid SMANET_ADHOC \
      --adhoc-ip 10.10.0.1/24 --discovery "$@"
    ;;

  client-adhoc)
    # Ad-hoc Wi‑Fi client with sensible defaults
    exec "${SMANET_CMD[@]}" --client --adhoc --adhoc-ssid SMANET_ADHOC \
      --adhoc-ip 10.10.0.10/24 "$@"
    ;;

  ""|-h|--help)
    cat <<EOF
Usage:
  ./run.sh server [EXTRA_ARGS...]
  ./run.sh client [EXTRA_ARGS...]
  ./run.sh server-adhoc [EXTRA_ARGS...]
  ./run.sh client-adhoc [EXTRA_ARGS...]

server:
  Runs 'smanet --server' (simple server on normal network).

client:
  Runs 'smanet --client' (simple client on normal network).

server-adhoc:
  Runs an ad-hoc Wi‑Fi server with:
    --adhoc --adhoc-ssid SMANET_ADHOC --adhoc-ip 10.10.0.1/24 --discovery

client-adhoc:
  Runs an ad-hoc Wi‑Fi client with:
    --adhoc --adhoc-ssid SMANET_ADHOC --adhoc-ip 10.10.0.10/24

Any EXTRA_ARGS are appended to the underlying smanet command.
EOF
    ;;

  *)
    echo "Unknown mode: '$mode'" >&2
    echo "Run ./run.sh --help for usage." >&2
    exit 1
    ;;
esac


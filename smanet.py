#!/usr/bin/env python3
"""
Single-file entry to run the S-MANET CLI without installing the package.
From repo root:
  python smanet.py --help
  python smanet.py client scan
  python smanet.py client get / --host 127.0.0.1
  python smanet.py server start --config config/example.yaml
"""
import sys
from pathlib import Path

_root = Path(__file__).resolve().parent
_src = _root / "src"
# Ensure "smanet" is the package in src/ (not this script) and "smanet_cli" is in root
for s in (str(_root), str(_src)):
    if s not in sys.path:
        sys.path.insert(0, s)
# Force src first so "import smanet" gets src/smanet/ not smanet.py
try:
    sys.path.remove(str(_src))
except ValueError:
    pass
sys.path.insert(0, str(_src))


def main() -> int:
    from smanet_cli.main import main as _main
    return _main()


if __name__ == "__main__":
    sys.exit(main())

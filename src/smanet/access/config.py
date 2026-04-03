"""
Load policy from YAML or JSON config file.
"""
import json
import os
from pathlib import Path

from smanet.access.policy import Policy, Rule


def _rule_from_dict(d: dict) -> Rule:
    path_prefix = d.get("path_prefix", "/")
    if not isinstance(path_prefix, str):
        path_prefix = str(path_prefix)
    allow_read = d.get("allow_read", True)
    allow_list = d.get("allow_list", True)
    node_id = None
    node_id_hex = d.get("node_id_hex") or d.get("node_id")
    if node_id_hex:
        node_id = bytes.fromhex(node_id_hex) if isinstance(node_id_hex, str) else node_id_hex
        if len(node_id) != 32:
            raise ValueError("node_id must be 32 bytes (64 hex chars)")
    username = d.get("username")
    if username is not None:
        username = str(username).strip()
    if node_id is None and not username:
        raise ValueError("Rule must have username and/or node_id_hex")
    return Rule(
        path_prefix=path_prefix,
        allow_read=bool(allow_read),
        allow_list=bool(allow_list),
        node_id=node_id,
        username=username,
    )


def load_policy(path: str | Path) -> Policy:
    """
    Load policy from a YAML or JSON file.
    Expected keys: share_root (str), rules (list of dicts with node_id_hex, path_prefix, allow_read, allow_list).
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    raw = path.read_text()
    ext = path.suffix.lower()

    if ext in (".json",):
        data = json.loads(raw)
    elif ext in (".yaml", ".yml"):
        try:
            import yaml
        except ImportError:
            raise ImportError("PyYAML required for YAML config. Install with: pip install pyyaml")
        data = yaml.safe_load(raw)
    else:
        # Try JSON first, then YAML
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            try:
                import yaml
                data = yaml.safe_load(raw)
            except ImportError:
                raise ValueError("Config must be JSON or YAML (install pyyaml for YAML)")
            if data is None:
                raise ValueError("Empty or invalid config")

    if not isinstance(data, dict):
        raise ValueError("Config root must be a dict")

    share_root = data.get("share_root")
    if share_root is None:
        raise ValueError("Config missing share_root")
    share_root = os.path.abspath(os.path.expanduser(str(share_root)))

    rules_data = data.get("rules", [])
    if not isinstance(rules_data, list):
        raise ValueError("Config rules must be a list")
    rules = [_rule_from_dict(r) for r in rules_data]

    return Policy(share_root=share_root, rules=rules)

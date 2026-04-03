"""
Types for discovered S-MANET nodes.
"""
from dataclasses import dataclass


@dataclass
class DiscoveredNode:
    """A node discovered via UDP broadcast (name, address, port)."""
    name: str
    address: str
    port: int

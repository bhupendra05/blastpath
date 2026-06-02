"""The environment model: nodes (assets/identities) and attacker-transition edges."""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Dict, List, Union


@dataclass
class Node:
    id: str
    type: str = "node"
    label: str = ""
    is_entry: bool = False
    crown_jewel: bool = False


@dataclass
class Edge:
    src: str
    dst: str
    weight: float = 1.0      # attacker difficulty (lower = easier)
    technique: str = ""      # e.g. an ATT&CK technique


@dataclass
class Model:
    nodes: Dict[str, Node]
    edges: List[Edge]


def load_model(data: Union[str, dict]) -> Model:
    """Parse an environment model from JSON (string or dict)."""
    if isinstance(data, str):
        data = json.loads(data)

    nodes: Dict[str, Node] = {}
    for n in data.get("nodes", []):
        nid = n["id"]
        nodes[nid] = Node(
            nid,
            n.get("type", "node"),
            n.get("label", nid),
            bool(n.get("entry") or n.get("is_entry") or n.get("type") == "entry"),
            bool(n.get("crown_jewel") or n.get("jewel")),
        )

    edges: List[Edge] = []
    for e in data.get("edges", []):
        src = e.get("from", e.get("src"))
        dst = e.get("to", e.get("dst"))
        edges.append(Edge(src, dst, float(e.get("weight", 1.0)), e.get("technique", "")))

    for e in edges:  # auto-create any referenced-but-undeclared nodes
        for x in (e.src, e.dst):
            if x not in nodes:
                nodes[x] = Node(x, label=x)
    return Model(nodes, edges)

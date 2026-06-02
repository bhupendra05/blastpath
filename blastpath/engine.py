"""The analysis engine: attack paths, chokepoints, blast radius, and a risk verdict."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Dict, List

from .graph import Graph
from .model import Model

START = "__START__"
GOAL = "__GOAL__"


@dataclass
class Step:
    node: str
    label: str
    technique: str


@dataclass
class AttackPath:
    jewel: str
    difficulty: float
    steps: List[Step]

    def to_dict(self) -> dict:
        return {"jewel": self.jewel, "difficulty": self.difficulty,
                "steps": [asdict(s) for s in self.steps]}


@dataclass
class Chokepoint:
    node: str
    label: str
    critical: bool       # removing it disconnects ALL attack paths
    on_paths: int        # how many analyzed paths pass through it

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Report:
    risk_score: int = 0
    verdict: str = "SECURE"
    paths: List[AttackPath] = field(default_factory=list)
    chokepoints: List[Chokepoint] = field(default_factory=list)
    blast_radius: Dict[str, dict] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {"risk_score": self.risk_score, "verdict": self.verdict,
                "attack_paths": [p.to_dict() for p in self.paths],
                "chokepoints": [c.to_dict() for c in self.chokepoints],
                "blast_radius": self.blast_radius}


def _build(model: Model):
    g = Graph()
    for nid in model.nodes:
        g.add_node(nid)
    for e in model.edges:
        g.add_edge(e.src, e.dst, e.weight, e.technique)
    entries = [nid for nid, n in model.nodes.items() if n.is_entry]
    jewels = [nid for nid, n in model.nodes.items() if n.crown_jewel]
    for ent in entries:
        g.add_edge(START, ent, 0.0, "Initial access (entry point)")
    for j in jewels:
        g.add_edge(j, GOAL, 0.0, "")
    return g, entries, jewels


def analyze(model: Model, k: int = 6) -> Report:
    """Compute attack paths, chokepoints, blast radius, and an overall risk verdict."""
    rep = Report()
    g, entries, jewels = _build(model)
    if not entries or not jewels:
        return rep

    tech = {(u, v): t for u in g.adj for (v, _, t) in g.adj[u]}

    # ── attack paths: k cheapest routes from any entry to any crown jewel ──────
    for cost, full in g.yen(START, GOAL, k=k):
        inner = full[1:-1]
        if not inner:
            continue
        steps = [Step(full[i], model.nodes[full[i]].label, tech.get((full[i - 1], full[i]), ""))
                 for i in range(1, len(full) - 1)]
        rep.paths.append(AttackPath(inner[-1], round(cost, 2), steps))

    # ── chokepoints ───────────────────────────────────────────────────────────
    internal = [nid for nid, n in model.nodes.items() if not n.is_entry and not n.crown_jewel]
    on_paths = {nid: 0 for nid in internal}
    for p in rep.paths:
        for s in p.steps:
            if s.node in on_paths:
                on_paths[s.node] += 1
    for nid in internal:
        critical = GOAL not in g.reachable(START, banned_nodes=frozenset({nid}))
        if critical or on_paths[nid] > 0:
            rep.chokepoints.append(Chokepoint(nid, model.nodes[nid].label, critical, on_paths[nid]))
    rep.chokepoints.sort(key=lambda c: (-int(c.critical), -c.on_paths))

    # ── blast radius from each entry ──────────────────────────────────────────
    for ent in entries:
        reach = g.reachable(ent)
        reach.discard(GOAL)
        jr = [model.nodes[j].label for j in jewels if j in reach]
        rep.blast_radius[ent] = {"label": model.nodes[ent].label,
                                 "nodes_reachable": len(reach) - 1,
                                 "crown_jewels": len(jr), "jewels": jr}

    # ── risk score ────────────────────────────────────────────────────────────
    easiest = min(p.difficulty for p in rep.paths)
    max_jr = max(v["crown_jewels"] for v in rep.blast_radius.values())
    score = 50 + max(0, 30 - int(easiest) * 5) + min(len(rep.paths), 5) * 2 + max_jr * 4
    rep.risk_score = min(100, score)
    rep.verdict = "CRITICAL" if score >= 75 else "HIGH" if score >= 55 else "MEDIUM"
    return rep
